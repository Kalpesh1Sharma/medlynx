"""Checkpointed screening, verification and optional self-addressed human review."""

import json
import re
import sqlite3
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict
from uuid import UUID, uuid4

from filelock import FileLock
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith import tracing_context

from . import approval, gmail
from .agents import critic
from .agents.eligibility import screen
from .agents.search import search
from .agents.summarizer import Draft, summarize
from .ledger import Ledger
from .metrics import timed
from .models import Result
from .provider import Ollama, ProviderError
from .reviews import Finding, Review, Round
from .screening import Decision, decide
from .semantic import Call, LocalReader, supported

DB = Path(".medlynx/screening.sqlite")
PUBLIC_QUERY = "metformin[tiab] AND cardiovascular[tiab] AND type 2 diabetes[tiab] AND randomized controlled trial[pt]"
SCOPE = "cardiovascular outcomes with metformin in adults with type 2 diabetes"


class State(TypedDict, total=False):
    review: bool
    version: int
    detailed: bool
    snapshot_json: str
    archive_json: list[str]
    delivery: dict
    question: str
    source: Literal["synthetic", "pubmed"]
    mode: Literal["rules", "ollama", "hybrid"]
    history_json: list[str]
    calls_json: list[str]
    terminal: str
    max_revisions: int
    limit: int
    # Explicit JSON boundaries preserve strict nested tuple contracts on restore.
    retrieval_json: str
    decisions_json: list[str]
    draft_json: str
    status: str
    detail: str
    steps: list[str]
    timeline: list[str]


def validate(state: State):
    q = state["question"].strip().lower()
    source = state["source"]
    if (
        not q
        or len(q) > 500
        or source not in ("synthetic", "pubmed")
        or state["mode"] not in ("rules", "ollama", "hybrid")
        or type(state["max_revisions"]) is not int
        or not 0 <= state["max_revisions"] <= 2
        or not 1 <= state["limit"] <= 100
    ):
        return {
            "status": "invalid",
            "detail": "Check question, source, extraction mode and limits.",
        }
    if ("pubmed" in q and source != "pubmed") or ("synthetic" in q and source != "synthetic"):
        return {"status": "clarify", "detail": "Select one matching evidence source per run."}
    if re.search(
        r"\b(?:children|type 1|t1dm|pediatric|mice|cancer|pregnancy|animals?|hypertension only)\b",
        q,
    ):
        return {"status": "unsupported", "detail": f"Supported scope: {SCOPE}."}
    eligibility = (
        source == "synthetic"
        and "synthetic" in q
        and re.search(r"\b(?:qualify|eligible|screening|include|included)\b", q)
    )
    scoped = "metformin" in q and re.search(
        r"\b(?:cardiovascular|stroke|heart attack|myocardial infarction)\b", q
    )
    if not (eligibility or scoped):
        return {"status": "clarify", "detail": f"Please confirm the demonstration scope: {SCOPE}."}
    return {"status": "validated", "detail": f"Fixed demonstration scope: {SCOPE}."}


def build_graph(
    saver, *, retrieve=search, provider=None, draft_builder=summarize, root=DB.parent, sender=None
):
    reader = None
    ledger = Ledger(root)

    def call_log():
        return [call.model_dump_json() for call in reader.calls] if reader else []

    def fetch(state):
        nonlocal reader
        reader = None
        source = state["source"]
        try:
            # Never forward user text or evidence to PubMed in the workflow.
            result = (
                retrieve(source, SCOPE)
                if source == "synthetic"
                else retrieve(source, PUBLIC_QUERY, recent=True, limit=state["limit"])
            )
            if result.source != source:
                raise ValueError
            status = result.status
            if (
                source == "synthetic"
                and status == "ok"
                and result.total_matches != len(result.hits)
            ):
                status = "partial"
            detail = {
                "empty": "Search returned no records.",
                "failed": "Retrieval failed. Inspect source warnings.",
            }.get(status, state["detail"])
            return {
                "detail": detail,
                "retrieval_json": result.model_dump_json(),
                "status": status,
                "terminal": status,
                "steps": ["validate", "retrieve"],
                "timeline": [*state["timeline"], "retrieve"],
            }
        except (OSError, RuntimeError, ValueError, ImportError):
            return {
                "status": "failed",
                "terminal": "failed",
                "detail": "Retrieval failed. Check model files, source and storage.",
                "steps": ["validate", "retrieve"],
                "timeline": [*state["timeline"], "retrieve"],
            }

    def evaluate(state):
        nonlocal reader
        result = Result.model_validate_json(state["retrieval_json"])
        record = result.hits[len(state["decisions_json"])].record
        extractor = (provider or Ollama()) if state["mode"] == "ollama" else None
        decision = screen(record, extractor)
        if state["mode"] == "hybrid" and not decision.issues:
            before = len(call_log())
            problems = ()
            try:
                if reader is None:
                    reader = LocalReader()
                reader.read(record, "screen", lambda p: supported(p, decision))
            except ProviderError:
                problems = ("Unverified local design or enrollment reading",)
            decision = decide(
                record.record_id, decision.observations, problems, len(call_log()) - before
            )
        return {
            "calls_json": call_log(),
            "decisions_json": [*state["decisions_json"], decision.model_dump_json()],
            "steps": [*state["steps"], "screen"],
            "timeline": [*state["timeline"], "screen"],
        }

    def after_screen(state):
        if len(state["decisions_json"]) < len(
            Result.model_validate_json(state["retrieval_json"]).hits
        ):
            return "screen"
        return "summarize"

    def compose(state):
        decisions = [Decision.model_validate_json(item) for item in state["decisions_json"]]
        retrieval = Result.model_validate_json(state["retrieval_json"])
        pairs = zip(retrieval.hits, decisions, strict=True)
        eligible = [(hit.record, d) for hit, d in pairs if d.verdict == "Include"]
        steps = [*state["steps"], "summarize"]
        try:
            draft = draft_builder(state["source"], eligible, retrieval=retrieval)
            if state["history_json"]:
                last = Round.model_validate_json(state["history_json"][-1])
                # Reuse checked rows for prose-only corrections. Rebuild all rows
                # together if any row, citation set or provenance needs attention.
                if all(f.affected == "synthesis" for f in last.review.findings):
                    draft = draft.model_copy(update={"rows": last.draft.rows})
        except ValueError:
            return {
                "status": "draft_failed",
                "terminal": "draft_failed",
                "timeline": [*state["timeline"], "summarize"],
                "steps": steps,
                "detail": "Inconsistent study results. Inspect the original counts and denominators.",
            }
        status = "draft" if eligible else "no_eligible"
        detail = (
            "Draft awaiting verification. No approval or delivery."
            if eligible
            else "No study met all verified criteria. Inspect exclusions and unresolved fields."
        )
        if any(d.issues for d in decisions):
            status = "extraction_incomplete"
            detail = "Some model extractions failed verification. Inspect review reasons."
        if state["status"] == "partial":
            status = "partial"
            detail = "Incomplete retrieval. Results are restricted to the available records."
        return {
            "status": status,
            "draft_json": draft.model_dump_json(),
            "timeline": [*state["timeline"], "summarize"],
            "steps": steps,
            "detail": detail,
        }

    def critique(state):
        nonlocal reader
        draft = Draft.model_validate_json(state["draft_json"])
        history = state["history_json"]
        try:
            result = Result.model_validate_json(state["retrieval_json"])
            decisions = [Decision.model_validate_json(d) for d in state["decisions_json"]]
            if state["mode"] == "hybrid" and reader is None:
                # A human content revision can resume in a fresh process.
                reader = LocalReader()
                reader.calls.extend(Call.model_validate_json(c) for c in state["calls_json"])
            report = critic.check(result, decisions, draft, reader)
            # Revalidate even an object constructed without normal Pydantic validation.
            report = Review.model_validate_json(report.model_dump_json())
        except Exception:  # noqa: BLE001 - isolate verifier faults without leaking provider data
            # Provider errors and malformed verdicts must never advance the workflow.
            issue = Finding(
                issue_id="CRITIC_FAILURE",
                severity="critical",
                affected="review",
                explanation="Critic unavailable or returned an invalid review.",
                correction="Inspect the verifier before rerunning.",
                repairable=False,
            )
            report = Review(status="blocked", findings=(issue,), blocking=(issue.issue_id,))
        entry = Round(revision=len(history), draft=draft, review=report)
        if report.status == "revise":
            terminal = "revise" if len(history) < state["max_revisions"] else "revision_exhausted"
        elif report.status == "blocked":
            terminal = "blocked"
        else:
            terminal = "verified" if state["status"] == "draft" else state["status"]
        detail = {
            "verified": "Passed configured evidence checks. No approval or delivery.",
            "blocked": "Verification blocked. Inspect the latest findings.",
            "revision_exhausted": "Unresolved blocking issues after the revision budget.",
            "revise": "Rebuild affected evidence from the original records.",
        }.get(terminal, state["detail"])
        return {
            "terminal": terminal,
            "timeline": [*state["timeline"], "critic"],
            "detail": detail,
            "history_json": [*history, entry.model_dump_json()],
            "calls_json": call_log(),
        }

    def prepare(state, config):
        snapshot = approval.create(
            state, config["configurable"]["thread_id"], approval.self_address(root)
        )
        ledger.register(snapshot)
        return {
            "snapshot_json": snapshot.model_dump_json(),
            "terminal": "awaiting_review",
            "timeline": [*state["timeline"], "prepare"],
            "detail": "Review the exact message locally. No decision has been made.",
        }

    def human(state, config):
        snapshot = approval.checked(state, config["configurable"]["thread_id"], root)
        # LangGraph restarts this function on resume. No side effects above interrupt.
        raw = interrupt(snapshot.model_dump(mode="json"))
        reply = approval.Reply.model_validate_json(raw)
        reply.validate_for(snapshot)
        ledger.decide(snapshot, reply)
        entry = json.dumps(
            {
                "snapshot": snapshot.model_dump(mode="json"),
                "reply": reply.model_dump(mode="json"),
                "at": datetime.now(UTC).isoformat(),
                "rounds": [json.loads(item) for item in state["history_json"]],
                "retrieval": json.loads(state["retrieval_json"]),
                "decisions": [json.loads(item) for item in state["decisions_json"]],
                "model_calls": [json.loads(item) for item in state["calls_json"]],
            }
        )
        update = {
            "timeline": [*state["timeline"], "human"],
            "archive_json": [*state["archive_json"], entry],
        }
        if reply.action in ("reject", "approve"):
            return {
                **update,
                "terminal": "approved" if reply.action == "approve" else "rejected",
                "detail": "Explicit review decision recorded.",
            }
        if state["version"] > approval.CHANGE_LIMIT:
            return {
                **update,
                "terminal": "human_revision_exhausted",
                "detail": "No further human revisions permitted. No send.",
            }
        update.update(
            version=state["version"] + 1, history_json=[], draft_json="", snapshot_json=""
        )
        if reply.action == "changes":
            return {**update, "terminal": "recompose", "detailed": not state["detailed"]}
        return {
            **update,
            "terminal": "rescope",
            "source": reply.source,
            "limit": reply.limit,
            "question": SCOPE,
            "status": "validated",
            "detail": f"New source for {SCOPE}.",
            "retrieval_json": "",
            "decisions_json": [],
            "calls_json": [],
        }

    def dispatch(state, config):
        snapshot = approval.checked(state, config["configurable"]["thread_id"], root)
        if state["terminal"] != "approved":
            raise ValueError("Explicit approval required")
        result = ledger.dispatch(snapshot, sender or (lambda s: gmail.send_once(root, s)))
        status = result["status"]
        return {
            "delivery": result,
            "terminal": "unknown" if status == "reserved" else status,
            "timeline": [*state["timeline"], "dispatch"],
            "detail": {
                "accepted": "Gmail accepted the message. Receipt is unconfirmed.",
                "failed": "Delivery failed. Check the ledger. No automatic retry.",
            }.get(status, "Unknown outcome. Inspect Gmail Sent manually. Do not resend."),
        }

    def after_critic(state):
        if state["terminal"] == "revise":
            return "summarize"
        return "prepare" if state["terminal"] == "verified" and state.get("review") else END

    graph = StateGraph(State)
    for name, node in [
        ("validate", validate),
        ("retrieve", fetch),
        ("screen", evaluate),
        ("summarize", compose),
        ("critic", critique),
        ("prepare", prepare),
        ("human", human),
        ("dispatch", dispatch),
    ]:
        graph.add_node(name, timed(name)(node))
    graph.add_edge(START, "validate")
    graph.add_conditional_edges(
        "validate", lambda s: "retrieve" if s["status"] == "validated" else END, ["retrieve", END]
    )
    graph.add_conditional_edges(
        "retrieve", lambda s: "screen" if s["status"] in ("ok", "partial") else END, ["screen", END]
    )
    graph.add_conditional_edges("screen", after_screen, ["screen", "summarize"])
    graph.add_conditional_edges(
        "summarize", lambda s: END if s["status"] == "draft_failed" else "critic", ["critic", END]
    )
    graph.add_conditional_edges("critic", after_critic, ["summarize", "prepare", END])
    graph.add_edge("prepare", "human")
    graph.add_conditional_edges(
        "human",
        lambda s: {"approved": "dispatch", "recompose": "summarize", "rescope": "retrieve"}.get(
            s["terminal"], END
        ),
        ["dispatch", "summarize", "retrieve", END],
    )
    graph.add_edge("dispatch", END)
    return graph.compile(checkpointer=saver)


def execute(
    request: State | None = None,
    *,
    run_id: str | None = None,
    db: Path = DB,
    retrieve=search,
    provider=None,
    draft_builder=summarize,
    reply: approval.Reply | None = None,
    sender=None,
):
    """Start a fresh run, or read a previous checkpoint without re-executing it."""
    if request is not None and run_id is not None:
        raise ValueError("Cannot overwrite a run")
    thread = str(UUID(run_id)) if run_id else str(uuid4())
    if reply is not None and not run_id:
        raise ValueError("A pending run is required")
    config = {"configurable": {"thread_id": thread}, "recursion_limit": 350}
    serde = JsonPlusSerializer(allowed_msgpack_modules=[])
    db.parent.mkdir(exist_ok=True, parents=True)
    with (
        tracing_context(enabled=False),
        FileLock(str(db.parent / f"{thread}.lock"), timeout=15)
        if reply is not None
        else nullcontext(),
        closing(sqlite3.connect(db, check_same_thread=False)) as conn,
    ):
        graph = build_graph(
            SqliteSaver(conn, serde=serde),
            retrieve=retrieve,
            provider=provider,
            draft_builder=draft_builder,
            root=db.parent,
            sender=sender,
        )
        if request is not None:
            if request.get("review") is True:
                approval.self_address(db.parent)
            initial = State(
                review=request.get("review") is True,
                detailed=False,
                version=1,
                archive_json=[],
                question=request.get("question", ""),
                source=request.get("source", "synthetic"),
                limit=request.get("limit", 20),
                mode=request.get("mode", "rules"),
                decisions_json=[],
                max_revisions=request.get("max_revisions", 2),
                history_json=[],
                calls_json=[],
                steps=["validate"],
                timeline=["validate"],
            )
            graph.invoke(initial, config, durability="sync")
        snapshot = graph.get_state(config)
        if not snapshot.values:
            raise ValueError("Unknown workflow run")
        if reply is not None:
            if snapshot.next != ("human",) or not snapshot.interrupts:
                raise ValueError("No pending human decision")
            reply = approval.Reply.model_validate_json(reply.model_dump_json())
            reply.validate_for(approval.checked(snapshot.values, thread, db.parent))
            graph.invoke(Command(resume=reply.model_dump_json()), config, durability="sync")
            snapshot = graph.get_state(config)
        state = dict(snapshot.values)
        if snapshot.next == ("human",) and snapshot.interrupts:
            state["terminal"] = "awaiting_review"
        elif snapshot.next:
            state = {
                **state,
                "status": "interrupted",
                "terminal": "interrupted",
                "detail": "Incomplete checkpoint. Inspect the delivery ledger before any action.",
            }
        if raw := state.pop("snapshot_json", None):
            state["snapshot"] = approval.Snapshot.model_validate_json(raw).model_dump(mode="json")
        if "archive_json" in state:
            state["approval_history"] = [json.loads(item) for item in state.pop("archive_json")]
        state["decisions"] = [
            Decision.model_validate_json(d).model_dump(mode="json")
            for d in state.pop("decisions_json", [])
        ]
        for key, schema in (("retrieval", Result), ("draft", Draft)):
            if raw := state.pop(key + "_json", None):
                state[key] = schema.model_validate_json(raw).model_dump(mode="json")
        if "history_json" in state:
            state["history"] = [
                Round.model_validate_json(item).model_dump(mode="json")
                for item in state.pop("history_json")
            ]
            state["model_calls"] = [
                Call.model_validate_json(item).model_dump(mode="json")
                for item in state.pop("calls_json")
            ]
            state.setdefault("terminal", state["status"])
        return {"run_id": thread, **state}
