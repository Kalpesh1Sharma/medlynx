"""Real graph and Streamlit reruns with isolated SQLite, retrieval and dispatch."""

import json
from copy import deepcopy
from uuid import uuid4

import httpx
import pytest
from filelock import FileLock
from streamlit.testing.v1 import AppTest
from test_approval import decide
from test_workflow import retrieval

from medlynx import approval, gmail
from medlynx.models import Hit, Result
from medlynx.retrieval.pubmed import PubMed
from medlynx.retrieval.synthetic import DATASET, load_records
from workstation import results, service, ui


def corpus():
    records, _ = load_records(DATASET)
    return Result(
        source="synthetic",
        query="fixed",
        order="test",
        status="ok",
        limit=len(records),
        total_matches=len(records),
        hits=tuple(Hit(record=r, rank=i) for i, r in enumerate(records.values(), 1)),
    )


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DB", tmp_path / "screening.sqlite")
    monkeypatch.setattr(service, "prepare_model", lambda: None)
    monkeypatch.setattr(gmail, "send_once", lambda *_: pytest.fail("Gmail must never be called"))
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    (tmp_path / "private").mkdir()
    (tmp_path / "private/self.txt").write_text("own@example.invalid", encoding="ascii")
    backend = service.workflow.execute
    stats = {"requests": [], "retrieve": lambda *_a, **_k: corpus()}

    def execute(*a, **kw):
        if a:
            stats["requests"].append(a[0])
        return backend(*a, **kw, retrieve=stats["retrieve"])

    monkeypatch.setattr(service.workflow, "execute", execute)
    return stats


def app():
    return AppTest.from_file("../app.py", default_timeout=20).run()


def click(at, name):
    next(b for b in at.button if b.label == name).click().run()
    assert not at.exception and not at.error


def html(at):
    return "\n".join(h.proto.body for h in at.get("html"))


def section(at, name):
    at.get("segmented_control")[0].set_value(name).run()
    assert not at.exception and not at.error


def test_screen_inspect_filter_evidence_and_reruns(isolated):
    at = app()
    assert not isolated["requests"]
    token = at.session_state["token"]
    click(at, "Run analysis")
    assert token != at.session_state["token"]
    report = service.restore(at.session_state["active"])
    assert report["terminal"] == "verified" and service.verified(report)
    for n, verdict in [(8, "screened"), (3, "Include"), (4, "Exclude"), (1, "Needs Review")]:
        assert f"{n}</b>{verdict}" in html(at)
    at.get("pills")[0].set_value("Needs Review").run()
    assert at.selectbox[0].options == ["SYN003"]
    assert "sample_size" in html(at)
    section(at, "Evidence")
    assert report["draft"]["synthesis"] in html(at)
    assert "12/120" in html(at) and "SYN003" not in html(at)
    section(at, "Timings")
    assert "retrieve" in html(at)
    at.run()
    click(at, "Run history")
    click(at, "Inspect run")
    assert len(isolated["requests"]) == len(service.history()) == 1
    assert service.delivery(report["run_id"]) is None


def test_real_controlled_revision_and_history(isolated):
    at = app()
    click(at, "Critic demo")
    click(at, "Run revision demo")
    r = service.restore(at.session_state["active"])
    assert [h["review"]["status"] for h in r["history"]] == ["revise", "verified"]
    assert "21/120" in html(at) and "12/120" in html(at)
    assert not r["review"] and r["timeline"].count("retrieve") == 1
    assert service.history()[0]["status"] == "verified"


def test_pending_read_only_stale_and_reject(isolated):
    at = app()
    at.checkbox[0].check().run()
    click(at, "Run analysis")
    ident = at.session_state["active"]
    r = service.restore(ident)
    assert service.history()[0]["status"] == "awaiting_review"
    snapshot = r["snapshot"]
    section(at, "Review")
    assert not any(snapshot["recipient"] in c.value for c in at.code)
    at.checkbox[0].check().run()
    for k in ("recipient", "subject", "body", "payload_hash"):
        assert any(c.value == snapshot[k] for c in at.code)
    assert not any(b.label.lower() in ("send", "approve", "reject") for b in at.button)
    at.run()
    assert service.restore(ident)["snapshot"] == snapshot and service.delivery(ident) is None
    assert set(json.loads(service.reduced(r))) == {"report", "source", "run_id"}
    reply = approval.Reply(
        action="reject", approval_id=uuid4(), version=1, payload_hash=snapshot["payload_hash"]
    )
    with pytest.raises(ValueError):
        service.workflow.execute(db=service.DB, run_id=ident, reply=reply)
    rejected = service.workflow.execute(
        db=service.DB,
        run_id=ident,
        reply=reply.model_copy(
            update={
                "approval_id": approval.Snapshot.model_validate_json(
                    json.dumps(snapshot)
                ).approval_id
            }
        ),
    )
    assert rejected["terminal"] == "rejected"
    at.run()
    assert "Rejected" in html(at) and service.delivery(ident) is None
    assert len(isolated["requests"]) == 1


@pytest.mark.parametrize(
    "status,size,expected",
    [
        ("empty", 70, "empty"),
        ("failed", 70, "failed"),
        ("ok", 50, "no_eligible"),
        ("partial", 70, "partial"),
    ],
)
def test_incomplete_results_never_export(isolated, status, size, expected):
    isolated["retrieve"] = lambda *_: retrieval(status=status, size=size)
    at = app()
    click(at, "Run analysis")
    run = service.restore(at.session_state["active"])
    assert run["terminal"] == expected and at.warning
    with pytest.raises(service.Notice):
        service.reduced(run)
    section(at, "Evidence")
    assert not at.get("download_button")


def test_public_timeout_and_question_isolation(isolated):
    calls = []

    def timeout(request):
        calls.append(request)
        raise httpx.ReadTimeout("private diagnostic")

    def live(source, query, **kwargs):
        assert (
            source == "pubmed" and "private" not in query and kwargs == {"recent": True, "limit": 3}
        )
        with httpx.Client(transport=httpx.MockTransport(timeout)) as c:
            return PubMed(c).search(query, 3)

    isolated["retrieve"] = live
    run, _ = service.start("pubmed", "rules", "private metformin stroke", 3)
    assert run["terminal"] == "failed" and len(calls) == 3
    assert "private diagnostic" not in str(run["retrieval"]["warnings"])


def test_pubmed_screen(isolated):
    isolated["retrieve"] = lambda *_a, **_kw: retrieval(source="pubmed")
    at = app()
    at.selectbox[0].set_value("pubmed").run()
    at.number_input[0].set_value(3).run()
    click(at, "Run analysis")
    assert isolated["requests"][0]["limit"] == 3
    assert "PMID:123" in html(at) and at.get("link_button")


@pytest.mark.parametrize("question", ["", "children on metformin with stroke", "hello", "Q" * 501])
def test_invalid_never_runs(isolated, question):
    with pytest.raises(service.Notice):
        service.start("synthetic", "rules", question, 5)
    assert not isolated["requests"]


def test_unavailable_models_and_lock(isolated, monkeypatch):
    monkeypatch.setattr(service, "model_ready", lambda: False)
    at = app()
    at.selectbox[1].set_value("hybrid").run()
    click(at, "Run analysis")
    assert "Ollama" in at.warning[0].value
    with (
        FileLock(service.DB.parent / "workstation.lock"),
        pytest.raises(service.Notice, match="Another local analysis"),
    ):
        service.start("synthetic", "rules", service.QUESTION, 5)

    def fail():
        raise ValueError("sensitive")

    monkeypatch.setattr(service, "prepare_model", fail)
    with pytest.raises(service.Notice, match="MiniLM"):
        service.start("synthetic", "rules", service.QUESTION, 5)
    assert not isolated["requests"]


def test_unknown_history_and_exception_redaction(isolated, monkeypatch):
    assert service.history() == []
    for identifier in ("bad", str(uuid4())):
        with pytest.raises(service.Notice):
            service.restore(identifier)

    def broken(*args, **kwargs):
        raise RuntimeError("sensitive diagnostic")

    monkeypatch.setattr(service, "start", broken)
    at = app()
    next(b for b in at.button if b.label == "Run analysis").click().run()
    assert at.error and not at.exception and "sensitive" not in at.error[0].value
    at.run()
    assert not at.error and not isolated["requests"]


def test_artifact_views_offline_and_missing_reports(isolated, tmp_path, monkeypatch):
    at = app()
    click(at, "Evaluation")
    m = service.report("heldout-hybrid")["metrics"]
    assert f"{m['accuracy']:.2%}" in html(at) and "HOLD07" in html(at) and "HOLD20" in html(at)
    assert "25.26 s" in html(at) and "0.9084" in html(at)
    for item in ("Development", "Original corpus", "Live sample", "Critic challenge"):
        section(at, item)
    click(at, "Observability")
    assert len(at.code) >= 2 and "credential" not in html(at)
    monkeypatch.setattr(service, "REPORTS", tmp_path)
    click(at, "Evaluation")
    assert "unavailable" in at.warning[0].value and not isolated["requests"]


def test_html_and_export_safety(isolated, monkeypatch):
    raw = '<script>alert(1)</script><img src="https://example.invalid">'
    rendered = []
    monkeypatch.setattr(ui.st, "html", rendered.append)
    ui.prose(raw)
    ui.table("demo", ["Study"], [[raw]])
    assert all("<script" not in v and "<img" not in v and "&lt;script" in v for v in rendered)
    run, _ = service.start("synthetic", "rules", service.QUESTION, 1)
    changed = deepcopy(run)
    changed["draft"]["synthesis"] = "changed"
    with pytest.raises(service.Notice):
        service.reduced(changed)
    assert "sample_size" in results.reasons(
        service.workflow.Decision.model_validate_json(json.dumps(run["decisions"][2]))
    )


@pytest.mark.parametrize("outcome", ["accepted", "failed", "unknown"])
def test_ui_reads_controlled_delivery_without_resend(isolated, outcome):
    pending, _ = service.start("synthetic", "rules", service.QUESTION, 5, review=True)
    ident = pending["run_id"]
    attempts = []

    def fake(snapshot):
        attempts.append(snapshot.payload_hash)
        return (outcome, "fake-id", None) if outcome == "accepted" else (outcome, None, "transport")

    service.workflow.execute(
        db=service.DB, run_id=ident, reply=decide(pending, "approve"), sender=fake
    )
    at = app()
    click(at, "Human review")
    click(at, "Inspect run")
    assert {
        "accepted": "Accepted by Gmail",
        "failed": "Definitive failure",
        "unknown": "Unknown outcome",
    }[outcome] in html(at)
    assert "Inbox receipt unconfirmed" in html(at)
    if outcome == "accepted":
        service.Ledger(service.DB.parent).reconcile(ident, "received")
        at.run()
        assert "Candidate-confirmed receipt" in html(at)
    assert "gmail_id" not in service.delivery(ident)
    assert "fake-id" not in html(at) and attempts == [pending["snapshot"]["payload_hash"]]


def test_exhausted_revision_workflow_is_blocked(isolated, monkeypatch):
    original = service.revision_builder
    monkeypatch.setattr(service, "revision_builder", lambda: lambda *a, **kw: original()(*a, **kw))
    at = app()
    click(at, "Critic demo")
    click(at, "Run revision demo")
    r = service.restore(at.session_state["active"])
    assert r["terminal"] == "revision_exhausted" and len(r["history"]) == 3
    assert "0</b>remaining" in html(at) and not service.verified(r)
    assert not at.get("download_button")


def test_missing_run_and_reserved_ledger(isolated):
    pending, _ = service.start("synthetic", "rules", service.QUESTION, 5, review=True)
    with pytest.raises(service.Notice):
        service.restore(str(uuid4()))
    snapshot = approval.Snapshot.model_validate_json(json.dumps(pending["snapshot"]))
    ledger = service.Ledger(service.DB.parent)
    ledger.decide(snapshot, decide(pending, "approve"))
    ledger.reserve(snapshot)
    assert service.delivery(pending["run_id"])["status"] == "reserved"
    assert service.delivery(pending["run_id"])["receipt_confirmed_at"] is None
