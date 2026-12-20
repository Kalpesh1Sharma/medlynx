"""Adapters for trusted local checkpoints, an explicit run request and reduced reports."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from time import perf_counter
from uuid import UUID

from filelock import FileLock, Timeout
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from medlynx import approval, workflow
from medlynx.ledger import Ledger
from medlynx.metrics import measure
from medlynx.provider import ProviderError
from medlynx.retrieval.embeddings import prepare_model
from medlynx.semantic import LocalReader
from scripts.revision_demo import revision_builder

REPORTS = Path("artifacts/evaluation")
DB = workflow.DB
SOURCES = {"synthetic": "Synthetic assessment corpus", "pubmed": "Live PubMed"}
MODES = {"rules": "Rules only", "hybrid": "Hybrid · Qwen"}
VERDICTS = ("Include", "Exclude", "Needs Review")
QUESTION = (
    "Which trials examine cardiovascular outcomes with metformin in adults with type 2 diabetes?"
)


class Notice(Exception):
    """Only developer-authored, display-safe instructions."""


def report(name):
    try:
        return json.loads((REPORTS / f"phase6-{name}.json").read_bytes())
    except (OSError, ValueError):
        raise Notice(
            "Evaluation report unavailable. Restore the reviewed Phase 6 artifacts."
        ) from None


def model_ready():
    try:
        LocalReader()
        return True
    except ProviderError:
        return False


def start(source, mode, question, limit, review=False, demo=False):
    if demo:
        source, mode, question, limit, review = "synthetic", "rules", QUESTION, 5, False
    if (
        source not in SOURCES
        or mode not in MODES
        or type(limit) is not int
        or not 1 <= limit <= 100
    ):
        raise Notice("Choose a supported source, mode and record limit from 1 to 100.")
    req = workflow.State(
        source=source,
        mode=mode,
        question=question.strip(),
        limit=limit,
        max_revisions=2,
        review=review is True,
    )
    validation = workflow.validate(req)
    if validation["status"] != "validated":
        raise Notice(validation["detail"])
    if review:
        try:
            approval.self_address(DB.parent)
        except ValueError:
            raise Notice(
                "Configure your own recipient with medlynx configure-self first."
            ) from None
    if mode == "hybrid" and not model_ready():
        raise Notice(
            "Start local Ollama and check qwen2.5:3b with ollama list. Verify the pinned digest or select Rules only."
        )
    DB.parent.mkdir(parents=True, exist_ok=True)
    try:
        with FileLock(DB.parent / "workstation.lock", timeout=0), measure() as events:
            if source == "synthetic":
                try:
                    prepare_model()
                except (ValueError, OSError):
                    raise Notice(
                        "MiniLM files are missing or changed. Run uv run --frozen medlynx model."
                    ) from None
            begin = perf_counter()
            options = {"draft_builder": revision_builder()} if demo else {}
            run = workflow.execute(req, db=DB, **options)
            return run, {
                "ms": round((perf_counter() - begin) * 1000, 2),
                "events": events,
                "demo": demo,
            }
    except Timeout:
        raise Notice(
            "Another local analysis is running. Wait for it to finish before starting a new one."
        ) from None


def restore(run_id):
    try:
        if not DB.is_file():
            raise ValueError
        return workflow.execute(run_id=str(UUID(run_id)), db=DB)
    except (ValueError, KeyError, sqlite3.Error):
        raise Notice(
            "This checkpoint is missing or incompatible. Choose another saved run."
        ) from None


def history():
    """Index the latest state per thread without executing graph nodes or loading payloads into the UI."""
    if not DB.is_file():
        return []
    rows = []
    with closing(sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='checkpoints'").fetchone():
            return []
        saver = SqliteSaver(conn, serde=JsonPlusSerializer(allowed_msgpack_modules=[]))
        saver.is_setup = True  # Read-only database, no schema creation.
        threads = conn.execute(
            "SELECT thread_id FROM checkpoints WHERE checkpoint_ns='' GROUP BY thread_id ORDER BY MAX(rowid) DESC"
        ).fetchall()
        for (key,) in threads:
            try:
                ident = str(UUID(key))
                cp = saver.get({"configurable": {"thread_id": ident, "checkpoint_ns": ""}})
                v = cp["channel_values"]
                state = v.get("terminal", v.get("status", "incomplete"))
                if "branch:to:human" in v:
                    state = "awaiting_review"
                elif any(k.startswith("branch:to:") for k in v):
                    state = "interrupted"
                rows.append(
                    {
                        "id": ident,
                        "time": cp["ts"][:16].replace("T", " "),
                        "source": v.get("source"),
                        "mode": v.get("mode", "rules"),
                        "status": state,
                        "has_snapshot": bool(v.get("snapshot_json")),
                    }
                )
            except (KeyError, ValueError, TypeError):
                continue
    return rows


def delivery(run_id):
    ledger = Ledger(DB.parent)
    if not ledger.path.is_file():
        return None
    try:
        entry = ledger.inspect(str(UUID(run_id)))
    except ValueError:
        return None
    return {
        k: entry.get(k)
        for k in (
            "status",
            "reserved_at",
            "completed_at",
            "receipt_confirmed_at",
            "reconciled_at",
            "sent_observation",
        )
    }


def verified(run):
    history = run.get("history", [])
    return bool(
        run.get("status") == "draft"
        and history
        and history[-1]["review"]["status"] == "verified"
        and history[-1]["draft"] == run.get("draft")
        and run.get("terminal")
        in {
            "verified",
            "awaiting_review",
            "rejected",
            "accepted",
            "failed",
            "unknown",
            "approved",
            "human_revision_exhausted",
        }
        and run["draft"]["source"] == run["source"]
        and run["draft"]["rows"]
        and {r["citation"] for r in run["draft"]["rows"]}
        == {d["record_id"] for d in run["decisions"] if d["verdict"] == "Include"}
    )


def reduced(run):
    if not verified(run):
        raise Notice("A verified evidence report is required.")
    return json.dumps(
        {"source": run["source"], "run_id": run["run_id"], "report": run["draft"]},
        indent=2,
        ensure_ascii=False,
    )
