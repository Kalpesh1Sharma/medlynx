"""Explicit post-run export of fixed metadata from two public-safe demonstrations."""

import json
import math
import os
from datetime import UTC, datetime
from pathlib import Path
from time import sleep
from uuid import UUID, uuid4

import httpx

from medlynx.agents.summarizer import summarize
from medlynx.metrics import timed

from .data import load, source
from .run import brief, metadata, run, save

PROJECT = "medlynx-evaluation"
AWS_US = "https://aws.api.smith.langchain.com"
GCP_US = "https://api.smith.langchain.com"
API = f"{AWS_US}/runs"
RUN_ENDPOINTS = {AWS_US: API, GCP_US: f"{GCP_US}/runs"}
READ_DELAYS = (0, 1, 2, 4, 8)
SELECTS = (
    "id",
    "trace_id",
    "project_id",
    "parent_run_ids",
    "name",
    "inputs",
    "outputs",
    "error",
    "end_time",
)
KEY = Path(".medlynx/private/langsmith.key")
NAMES = {
    "validate": "Validate",
    "retrieve": "Search Agent",
    "screen": "Eligibility Agent",
    "summarize": "Summarizer Agent",
    "critic": "Critic Agent",
    "ollama": "Ollama chat",
    "lookup": "MiniLM and Qdrant",
}
FAILURES = {"unsupported", "invalid_schema", "provider_failure", "timeout"}


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid metric")
    return value


def timestamp(value):
    return datetime.fromisoformat(value).astimezone(UTC).isoformat()


def build(out, t):
    # Rebuild every field. Never serialize a state, prompt, event or provider object wholesale.
    if (
        out.get("review")
        or out.get("approval_history")
        or "delivery" in out
        or out["terminal"] != "verified"
        or out.get("source") != "synthetic"
        or not out["decisions"]
        or any(d["record_id"] not in {"DEV01", "DEV02"} for d in out["decisions"])
    ):
        raise ValueError("Only the verified development demonstrations may be exported")
    root = str(UUID(out["run_id"]))

    def span(name, kind, clock, parent=None):
        obj = {
            "id": str(uuid4()) if parent else root,
            "name": name,
            "session_name": PROJECT,
            "run_type": kind,
            "start_time": timestamp(clock["start_time"]),
            "end_time": timestamp(clock["end_time"]),
            "inputs": {},
            "outputs": {"duration_ms": number(clock["ms"])},
        }
        if parent:
            obj["parent_run_id"] = parent
        return obj

    calls = out["model_calls"]
    history = out["history"]
    stages = t["spans"]
    top = span("Medlynx evaluation", "chain", t)
    metrics = top["outputs"]
    metrics.update(
        terminal="verified",
        approval="not_requested",
        delivery="not_attempted",
        retrieval_ms=sum(number(e["ms"]) for e in stages if e["name"] == "retrieve"),
        inference_ms=sum(number(c["milliseconds"]) for c in calls),
        retries=sum(number(c["attempt"]) > 1 for c in calls),
        revisions=max(0, len(history) - 1),
        findings=sum(len(h["review"]["blocking"]) for h in history),
    )
    for label in ("Include", "Exclude", "Needs Review"):
        metrics[label.lower().replace(" ", "_")] = sum(
            d["verdict"] == label for d in out["decisions"]
        )
    spans = [top]
    parent = root
    inference = iter(calls)
    rounds = iter(history)
    for e in stages:
        key = e["name"]
        tool = key in ("lookup", "ollama")
        s = span(NAMES[key], "tool" if tool else "chain", e, parent if tool else root)
        spans.append(s)
        if not tool:
            parent = s["id"]
        if key == "critic":
            n = len(next(rounds)["review"]["blocking"])
            s["outputs"]["findings"] = n
            if n:
                s["error"] = "controlled_draft_rejected"
        if key == "ollama":
            c = next(inference)
            s["outputs"]["attempt"] = number(c["attempt"])
            for field in ("input_tokens", "output_tokens"):
                if c.get(field) is not None:
                    s["outputs"][field] = number(c[field])
            if c["outcome"] in FAILURES:
                s["error"] = c["outcome"]
            elif c["outcome"] != "accepted":
                raise ValueError("Invalid failure category")
    if next(inference, None) or next(rounds, None):
        raise ValueError("Incomplete timing")
    return spans


def credential():
    return os.getenv("LANGSMITH_API_KEY") or (
        KEY.read_text(encoding="ascii").strip() if KEY.is_file() else ""
    )


def readback(client, endpoint, payloads):
    """Resolve the project and compare each span using the explicitly selected v2 fields."""
    base = endpoint + "/api/v2"
    response = client.get(base + "/sessions", params={"name": PROJECT, "page_size": 1})
    response.raise_for_status()
    (project,) = [str(UUID(p["id"])) for p in response.json()["items"] if p["name"] == PROJECT]
    ancestors = {}
    for item in payloads:
        parent = item.get("parent_run_id")
        chain = [*ancestors[parent], parent] if parent else []
        ancestors[item["id"]] = chain
        for delay in READ_DELAYS:
            if delay:
                sleep(delay)
            response = client.get(
                f"{base}/runs/{UUID(item['id'])}",
                params={"project_id": project, "selects": SELECTS},
            )
            if response.status_code != 404:
                break
        response.raise_for_status()
        received = response.json()
        if (
            received.get("id") != item["id"]
            or received.get("project_id") != project
            or received.get("trace_id") != payloads[0]["id"]
            or received.get("parent_run_ids") != chain
            or received.get("name") != item["name"]
            or received.get("inputs")
            or received.get("outputs") != item["outputs"]
            or received.get("error") != item.get("error")
            or not received.get("end_time")
        ):
            return False
    return True


def export(out, t, *, publish=False, transport=None):
    """External results never enter graph state. One write per span and bounded readback."""
    try:
        payloads = build(out, t)
        if not publish:
            return {"status": "local_only", "spans": payloads}
        # Select a literal URL before reading credentials. Never join an untrusted URL.
        endpoint = os.environ.get("LANGSMITH_ENDPOINT", AWS_US).removesuffix("/")
        api = RUN_ENDPOINTS.get(endpoint)
        if api is None:
            return {"status": "invalid_endpoint"}
        headers = {}
        if tenant := os.getenv("LANGSMITH_WORKSPACE_ID"):
            try:
                headers["x-tenant-id"] = str(UUID(tenant))
            except ValueError:
                return {"status": "invalid_workspace"}
        key = credential()
        if not key:
            return {"status": "credential_missing"}
        headers["x-api-key"] = key
        with httpx.Client(
            transport=transport,
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(10, connect=3),
            headers=headers,
        ) as client:
            for item in payloads:
                response = client.post(api, json=item)
                response.raise_for_status()
            if not readback(client, endpoint, payloads):
                return {"status": "readback_mismatch"}
        return {
            "status": "confirmed",
            "trace_id": payloads[0]["id"],
            "project": PROJECT,
            "endpoint": endpoint,
            "spans_checked": len(payloads),
        }
    except httpx.HTTPStatusError as exc:
        return {"status": "http_failure", "code": exc.response.status_code}
    except Exception:  # noqa: BLE001 - no exception strings, secrets or workflow retries
        return {"status": "export_unverified"}


def demos(publish):
    from medlynx.retrieval.embeddings import Encoder
    from medlynx.retrieval.synthetic import SyntheticIndex

    path = Path(".medlynx/trace-demo")
    path.mkdir(parents=True, exist_ok=True)
    data = source(*load("development")[:2])
    corpus = path / "invented.json"
    corpus.write_text(
        json.dumps(
            {
                "dataset_name": "invented",
                "description": "fictional",
                "usage": "demo",
                "records": [h.record.model_dump(mode="json") for h in data.hits],
            }
        )
    )
    index = SyntheticIndex(Encoder(), corpus, path / "index")

    @timed("lookup")
    def retrieve(_source, query):
        return index.search(query)

    attempts = []

    def corrupt(*args, **kwargs):
        draft = summarize(*args, **kwargs)
        attempts.append(1)
        if len(attempts) == 1:
            return draft.model_copy(update={"synthesis": draft.synthesis + " Benefit is proven."})
        return draft

    reports = []
    for mode, builder in [("hybrid", summarize), ("rules", corrupt)]:
        meta = metadata("development-pair", mode)
        out, t = run(mode, retrieve=retrieve, draft_builder=builder)
        result = export(out, t, publish=publish)
        reports.append({**meta, **brief(out, t), "trace": result})
        print(mode, out["terminal"], result["status"], flush=True)
    save("external" if publish else "local-traces", reports)
    if any(r["trace"]["status"] != ("confirmed" if publish else "local_only") for r in reports):
        raise SystemExit(1)
