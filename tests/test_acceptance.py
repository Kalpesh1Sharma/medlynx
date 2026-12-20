"""Private acceptance checks use only fake credentials and offline evidence."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from medlynx import gmail
from medlynx.agents import critic
from medlynx.agents.eligibility import screen
from medlynx.agents.summarizer import summarize
from medlynx.models import Hit, Result
from medlynx.retrieval.synthetic import DATASET, load_records
from workstation import results, ui


def test_identifiers_cannot_determine_verdict_or_attribution():
    records = list(load_records(DATASET)[0].values())
    hits = tuple(
        Hit(record=r.model_copy(update={"record_id": f"ALT{i}"}), rank=i)
        for i, r in enumerate(records, 1)
    )
    result = Result(
        source="synthetic",
        query="fixed scope",
        order="given",
        status="ok",
        hits=hits,
        total_matches=8,
        limit=8,
    )
    decisions = [screen(h.record) for h in hits]
    assert [d.verdict for d in decisions] == [
        "Include",
        "Include",
        "Needs Review",
        *(["Exclude"] * 4),
        "Include",
    ]
    pairs = [(h.record, d) for h, d in zip(hits, decisions, strict=True) if d.verdict == "Include"]
    draft = summarize("synthetic", pairs, retrieval=result)
    assert critic.check(result, decisions, draft).status == "verified"
    assert [(r.citation, r.year, r.total, r.treatment, r.comparator) for r in draft.rows] == [
        ("ALT1", 2019, 240, "Metformin", "placebo"),
        ("ALT2", 2022, 320, "Metformin", "placebo"),
        ("ALT8", 2020, 160, "Metformin", "placebo"),
    ]
    for row, (record, _) in zip(draft.rows, pairs, strict=True):
        assert row.outcome in record.abstract and row.duration in row.outcome
        assert all(
            p in record.abstract for p in (*row.limitations, *row.supporting_text, *row.results)
        )
    second = draft.rows[1]
    assert (
        second.limitations[-1]
        == "Findings from this abstract alone do not establish the cause of the difference."
    )
    edited = second.model_copy(update={"limitations": second.limitations[:-1]})
    changed = draft.model_copy(update={"rows": (draft.rows[0], edited, draft.rows[2])})
    assert any(
        f.issue_id.startswith("LIMITATIONS-")
        for f in critic.check(result, decisions, changed).findings
    )


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_token_redirect_stops_before_replay(monkeypatch, status):
    sent = []

    def mock_send(adapter, request, **kwargs):
        sent.append((request.url, kwargs["verify"], kwargs["timeout"], adapter.max_retries.total))
        response = requests.Response()
        response.status_code = status
        response.headers["Location"] = "https://example.invalid/redirect"
        response._content_consumed = True
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", mock_send)
    with requests.Session() as s:
        gmail.restrict_tokens(s)
        assert not s.trust_env
        with pytest.raises(ValueError, match="redirect refused"):
            s.post(gmail.TOKEN, data={"code": "dummy"})
        for target in (
            "http://oauth2.googleapis.com/token",
            "https://example.invalid",
            gmail.TOKEN + "?x=1",
        ):
            with pytest.raises(ValueError, match="destination"):
                s.post(target)
    assert sent == [(gmail.TOKEN, True, (5, 30), 0)]


def test_google_refresh_attempt_budget(monkeypatch):
    calls = []

    def send(adapter, request, **kwargs):
        calls.append(request.url)
        r = requests.Response()
        r.status_code = 503
        r._content = b'{"error":"temporarily_unavailable"}'
        r._content_consumed = True
        return r

    from google.auth.exceptions import RefreshError

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    monkeypatch.setattr("time.sleep", lambda _: None)
    c = gmail.Credentials(
        token=None,
        refresh_token="fake",
        client_id="dummy",
        client_secret="dummy",
        token_uri=gmail.TOKEN,
        scopes=[gmail.SCOPE],
    )
    with requests.Session() as s:
        gmail.restrict_tokens(s)
        with pytest.raises(RefreshError):
            c.refresh(gmail.Request(session=s))
    assert calls == [gmail.TOKEN] * 3


def test_finished_screening_and_round_labels(monkeypatch):
    markup = []
    expanders = []
    from contextlib import nullcontext

    monkeypatch.setattr(ui, "st", SimpleNamespace(html=markup.append))
    monkeypatch.setattr(
        results,
        "st",
        SimpleNamespace(
            caption=lambda *_: None,
            subheader=lambda *a, **k: None,
            success=lambda *_: None,
            code=lambda *a, **k: None,
            expander=lambda name: expanders.append(name) or nullcontext(),
        ),
    )
    run = {
        "terminal": "verified",
        "max_revisions": 2,
        "timeline": ["screen", "critic"],
        "decisions": [{"verdict": "Needs Review"}],
        "history": [
            {
                "revision": n,
                "review": {"status": status, "findings": []},
                "draft": {"synthesis": "text", "rows": []},
            }
            for n, status in enumerate(("revise", "verified"))
        ],
    }
    ui.workflow(run)
    results.critic(run)
    assert "Completed · 1 for review" in markup[0]
    assert "rejected claims" in expanders[0] and "passed Critic checks" in expanders[1]


def test_private_defaults_and_release_metrics():
    import tomllib

    config = tomllib.loads(Path(".streamlit/config.toml").read_text())
    assert config["server"]["address"] == "127.0.0.1"
    assert config["server"]["enableXsrfProtection"] and config["server"]["enableCORS"]
    assert not config["browser"]["gatherUsageStats"]
    for mode, blocked in [("rules", 0), ("hybrid", 5)]:
        data = json.loads(Path(f"artifacts/evaluation/phase6-heldout-{mode}.json").read_bytes())
        m = data["metrics"]
        assert m["n"] == 22 and sum(r["expected"] == r["actual"] for r in data["results"]) == 20
        assert sum(m["correct_fields"].values()) == 174 and len(m["correct_fields"]) == 8
        assert m["macro_f1"] == 0.9084 and m["terminal"].get("blocked", 0) == blocked
        assert m["include_positive"] == {"tp": 5, "fp": 0, "fn": 1, "tn": 16}
