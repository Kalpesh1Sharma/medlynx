"""Medlynx evidence workflow with explicit local human decisions."""

import argparse
import json
import sqlite3
import sys
from time import perf_counter
from uuid import UUID, uuid4

import httpx
from pydantic import ValidationError

from .agents.search import search
from .retrieval.embeddings import Encoder, prepare_model


def prompt_review(report):
    from .approval import Reply

    if report.get("terminal") != "awaiting_review":
        raise ValueError("No pending review")
    s = report["snapshot"]
    print(
        "Local study limitations (untrusted source quotations, excluded from the email)",
        file=sys.stderr,
    )
    print(
        json.dumps(
            [
                {"citation": r["citation"], "limitations": r["limitations"]}
                for r in report["draft"]["rows"]
            ],
            ensure_ascii=True,
            indent=2,
        ),
        file=sys.stderr,
    )
    print(
        json.dumps({k: v for k, v in s.items() if k != "body"}, indent=2, ensure_ascii=True),
        file=sys.stderr,
    )
    print("Exact plain-text body follows", file=sys.stderr)
    print(s["body"], end="", file=sys.stderr)
    print(
        "End of body. Approval immediately attempts one real Gmail send to the displayed address.",
        file=sys.stderr,
    )
    print(
        "Enter APPROVE followed by a space and the entire payload_hash, REJECT, CHANGES (toggle follow-up details), or SCOPE synthetic 8 / SCOPE pubmed N. Blank cancels without deciding.",
        file=sys.stderr,
    )
    answer = input()
    params = {}
    if answer == "APPROVE " + s["payload_hash"]:
        action = "approve"
    elif answer in ("REJECT", "CHANGES"):
        action = answer.lower()
    elif answer.startswith("SCOPE "):
        fields = answer.split()
        if (
            len(fields) != 3
            or not fields[2].isdecimal()
            or (fields[1] == "synthetic" and fields[2] != "8")
        ):
            raise ValueError("Invalid scope. No decision.")
        params = {"source": fields[1], "limit": int(fields[2])}
        action = "scope"
    else:
        raise ValueError("No valid explicit decision. Review remains pending.")
    return Reply(
        action=action,
        approval_id=UUID(s["approval_id"]),
        version=s["version"],
        payload_hash=s["payload_hash"],
        **params,
    )


def run(args):
    if args.command in ("configure-self", "authorize", "review", "delivery", "reconcile"):
        from . import gmail
        from .ledger import Ledger
        from .workflow import DB, execute

        root = DB.parent
        if args.command == "delivery":
            return Ledger(root).inspect(str(UUID(args.run_id)))
        if not sys.stdin.isatty() or not sys.stderr.isatty():
            raise ValueError("Use an interactive private terminal")
        if args.command == "configure-self":
            print(
                "Enter your own Gmail address, then repeat it to confirm ownership.",
                file=sys.stderr,
            )
            gmail.configure(root, input(), input())
            return {"status": "configured"}
        if args.command == "authorize":
            gmail.authorize(root)
            return {"status": "authorized"}
        if args.command == "reconcile":
            run_id = str(UUID(args.run_id))
            ledger = Ledger(root)
            row = ledger.inspect(run_id)
            print(
                f"Inspect Gmail for subject reference [{row['approval_id']}]. Enter seen_sent, not_seen or received only after checking personally.",
                file=sys.stderr,
            )
            return ledger.reconcile(run_id, input())
        report = execute(run_id=args.run_id)
        result = execute(run_id=args.run_id, reply=prompt_review(report))
        return {
            k: result[k]
            for k in ("run_id", "terminal", "detail", "version", "delivery")
            if k in result
        }
    if args.command in ("run", "show"):
        from .workflow import execute

        if args.command == "show":
            return execute(run_id=args.run_id)
        return execute(
            {
                "question": args.question,
                "source": args.source,
                "mode": args.mode,
                "limit": args.pubmed_limit,
                "review": args.review,
            }
        )
    if args.command == "model":
        prepare_model(download=True)
        return {"model_verified": True}
    if args.command == "index":
        from .retrieval.synthetic import SyntheticIndex

        return SyntheticIndex(Encoder()).build()
    return search(args.source, args.query, limit=args.limit, recent=args.recent)


def main():
    parser = argparse.ArgumentParser(
        prog="medlynx", description="Clinical Evidence Intelligence | Private evidence workflow"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    workflow = commands.add_parser(
        "run", help="Screen the full synthetic corpus or a recent PubMed sample"
    )
    workflow.add_argument("--source", choices=["synthetic", "pubmed"], required=True)
    workflow.add_argument("--question", required=True)
    workflow.add_argument("--mode", choices=["rules", "ollama", "hybrid"], default="rules")
    workflow.add_argument("--pubmed-limit", type=int, default=20)
    workflow.add_argument(
        "--review",
        action="store_true",
        help="Pause verified results for explicit self-delivery review",
    )
    commands.add_parser("configure-self", help="Confirm your own Gmail address locally")
    commands.add_parser("authorize", help="Open browser for desktop Gmail send-only consent")
    for cmd, help_text in [
        ("review", "Inspect a pending snapshot and decide interactively"),
        ("delivery", "Read the independent delivery ledger"),
        ("reconcile", "Record a personal Gmail observation without resending"),
    ]:
        commands.add_parser(cmd, help=help_text).add_argument("--run-id", required=True)
    commands.add_parser("show", help="Read a local workflow checkpoint").add_argument(
        "--run-id", required=True
    )
    commands.add_parser("model", help="Download and verify pinned model files")
    commands.add_parser("index", help="Build or inspect the local synthetic index")
    search = commands.add_parser("search", help="Retrieve evidence without screening")
    search.add_argument("--source", required=True, choices=["synthetic", "pubmed"])
    search.add_argument(
        "--query", required=True, help="Local semantic question or public PubMed query"
    )
    search.add_argument(
        "--limit", type=int, help="Default: entire synthetic corpus or 20 PubMed results"
    )
    search.add_argument(
        "--recent", action="store_true", help="PubMed only: rolling five years through today (UTC)"
    )
    args = parser.parse_args()
    start = perf_counter()
    report = {"run_id": str(uuid4()), "operation": "medlynx." + args.command}
    try:
        result = run(args)
        if isinstance(result, dict):
            report.update(result)
        else:
            report.update(result.model_dump(mode="json"))
    except ValidationError:
        report.update(status="failed", error="Invalid evidence or retrieval contract")
    except ValueError as exc:
        report.update(status="failed", error=str(exc))
    except (EOFError, OSError, RuntimeError, httpx.HTTPError, ImportError, sqlite3.Error) as exc:
        report.update(
            status="failed",
            error=type(exc).__name__ + "; check local files, index lock or connection",
        )
    report["duration_ms"] = round((perf_counter() - start) * 1000)
    print(json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False))
    status = report.get("terminal", report.get("status"))
    if status in ("partial", "invalid", "clarify", "unsupported"):
        return 2
    return int(
        status
        in (
            "failed",
            "draft_failed",
            "interrupted",
            "extraction_incomplete",
            "blocked",
            "revision_exhausted",
            "human_revision_exhausted",
            "unknown",
            "reserved",
        )
    )


if __name__ == "__main__":
    sys.exit(main())
