"""Read-only views over one selected workflow result."""

import json
import re
from collections import Counter
from uuid import UUID

import streamlit as st

from medlynx.screening import Decision

from . import service
from .ui import label, prose, table, totals


def reasons(decision):
    parts = list(decision.failed)
    for field, description in [
        ("missing", "Missing"),
        ("conflicts", "Conflicting"),
        ("issues", "Unresolved"),
    ]:
        values = getattr(decision, field)
        if values:
            parts.append(description + " · " + ", ".join(values))
    return " · ".join(parts) or (
        "All criteria met" if decision.verdict == "Include" else "See observations"
    )


def fact(decision, key):
    if key in decision.conflicts:
        return "Conflicting"
    value = decision.value(key)
    if type(value) is bool:
        return "Yes" if value else "No"
    return value if value is not None else "Missing"


def screening(run):
    counts = Counter(d["verdict"] for d in run["decisions"])
    totals([("screened", sum(counts.values())), *((v, counts[v]) for v in service.VERDICTS)])
    if not counts:
        return
    selection = st.pills(
        "Filter by verdict", ["All", *service.VERDICTS], default="All", required=True
    )
    records = {h["record"]["record_id"]: h["record"] for h in run["retrieval"]["hits"]}
    decisions = [
        Decision.model_validate_json(json.dumps(d))
        for d in run["decisions"]
        if selection == "All" or d["verdict"] == selection
    ]
    if not decisions:
        st.info("No studies match this verdict. Choose another filter.")
        return
    rows = []
    for d in decisions:
        population = " · ".join(
            f"{caption} {fact(d, k)}"
            for caption, k in [("Human", "human"), ("Adult", "adult"), ("T2D", "type2")]
        )
        rows.append(
            [
                d.record_id,
                d.verdict,
                records[d.record_id].get("publication_year"),
                d.design,
                fact(d, "sample_size"),
                reasons(d),
                population,
                fact(d, "metformin"),
                fact(d, "cardiovascular"),
            ]
        )
    table(
        "Study screening",
        [
            "Source ID",
            "Verdict",
            "Year",
            "Design",
            "Enrolled",
            "Decision basis",
            "Population",
            "Metformin compared",
            "CV outcome",
        ],
        rows,
        badges=(1,),
    )
    st.caption(
        "Scroll the table horizontally for all fields. T2D means type 2 diabetes. CV means cardiovascular."
    )
    chosen = st.selectbox(
        "Inspect study", [d.record_id for d in decisions], key="study_" + run["run_id"]
    )
    d = next(x for x in decisions if x.record_id == chosen)
    r = records[chosen]
    with st.container(border=True):
        prose(r["title"])
        prose(reasons(d))
        if run["source"] == "pubmed":
            pmid = r["pmid"]
            prose(f"PMID {pmid} · {r.get('publication_date') or 'Date unavailable'}")
            if (
                pmid.isascii()
                and pmid.isdigit()
                and r.get("url") == f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            ):
                st.link_button("Open PubMed record", r["url"])
        st.subheader("Extracted facts", anchor=False)
        if d.observations:
            table(
                "Passage evidence",
                ["Field", "Value", "Source", "Evidence passage"],
                [[o.name, o.value, o.source, o.quote] for o in d.observations],
            )
        else:
            st.info("No usable observations.")
        with st.expander("Original abstract and metadata"):
            prose(r.get("abstract") or "Abstract unavailable.")
            st.code(
                json.dumps(
                    {k: v for k, v in r.items() if k != "abstract"}, indent=2, ensure_ascii=False
                ),
                language=None,
            )


def evidence(run):
    if not service.verified(run):
        st.warning(
            "No verified evidence report is available. Inspect screening and Critic findings."
        )
        return
    draft = run["draft"]
    st.subheader("Plain-language synthesis", anchor=False)
    prose(draft["synthesis"])
    st.subheader("Included studies", anchor=False)

    def fraction(counts, arm):
        return f"{counts[arm + '_events']}/{counts[arm + '_n']}" if counts else "Not established"

    table(
        "Verified evidence",
        [
            "Citation",
            "Design",
            "Enrolled",
            "Intervention",
            "Comparator",
            "Events · treatment",
            "Events · control",
            "Follow-up",
        ],
        [
            [
                x["citation"],
                x["design"],
                x["total"],
                x["treatment"],
                x["comparator"],
                fraction(x["counts"], "metformin"),
                fraction(x["counts"], "comparator"),
                x["duration"],
            ]
            for x in draft["rows"]
        ],
    )
    for index, x in enumerate(draft["rows"], 1):
        # Streamlit interprets expander labels as Markdown. Keep arbitrary identifiers in plain text.
        citation = x["citation"]
        safe_label = (
            citation
            if re.fullmatch(r"(?:SYN|DEV|HOLD|PMID:)[0-9]+", citation)
            else f"Study {index}"
        )
        with st.expander("Outcome and limitations · " + safe_label):
            prose(x["title"])
            prose(x["outcome"] or "Outcome definition unavailable.")
            prose("\n".join(x["limitations"]) or "Study limitations unavailable.")
            prose("\n".join(x["results"]) or "No result passage available.")
    prose("\n".join(draft["limitations"]))
    st.caption(
        "Abstracts only. Event counts alone cannot establish statistical significance. Outcomes are not pooled. This is not medical advice."
    )
    st.download_button(
        "Save verified report",
        service.reduced(run),
        file_name=f"medlynx-{run['run_id']}.json",
        mime="application/json",
        on_click="ignore",
        icon=":material/download:",
    )


def critic(run):
    history = run.get("history", [])
    if not history:
        st.info("No Critic round recorded for this checkpoint.")
        return
    used = history[-1]["revision"]
    totals(
        [
            ("latest verdict", label(history[-1]["review"]["status"])),
            ("revisions", used),
            ("remaining", max(0, run["max_revisions"] - used)),
        ]
    )
    st.caption(
        "Verification can miss shared extraction errors. Passing these checks does not establish clinical correctness."
    )
    for h in history:
        review = h["review"]
        st.subheader(f"Draft {h['revision'] + 1} · {label(review['status'])}", anchor=False)
        if not review["findings"]:
            st.success("No blocking findings in this round.")
        for finding in review["findings"]:
            with st.container(border=True):
                prose(
                    " · ".join(
                        [
                            label(finding["severity"]),
                            finding["issue_id"],
                            finding["affected"],
                            finding.get("source_id") or "Report",
                        ]
                    )
                )
                prose(finding["explanation"])
                prose("\n".join(finding["evidence"]) or "No supporting passage recorded.")
                prose("Requested correction · " + finding["correction"])
        outcome = "passed Critic checks" if review["status"] == "verified" else "rejected claims"
        with st.expander(f"Inspect draft {h['revision'] + 1} · {outcome}"):
            prose(h["draft"]["synthesis"])
            st.code(json.dumps(h["draft"]["rows"], indent=2, ensure_ascii=False), language=None)


def review(run):
    # Re-read the authoritative snapshot when this view opens. No Reply or dispatch path.
    fresh = service.restore(run["run_id"])
    if (fresh.get("snapshot"), fresh.get("terminal")) != (run.get("snapshot"), run.get("terminal")):
        st.warning("This view is stale. Reopen the latest checkpoint from Run history.")
        return
    snapshot = fresh.get("snapshot")
    st.subheader("Human review", anchor=False)
    if not snapshot:
        st.info("No frozen message for this run. A verified analysis alone grants no approval.")
    else:
        prose(
            f"Version {snapshot['version']} · Critic {snapshot['critic']} · {label(fresh['terminal'])}"
        )
        st.caption("Payload SHA-256")
        st.code(snapshot["payload_hash"], language=None)
        if st.checkbox(
            "Reveal private recipient, exact message and frozen evidence",
            key="reveal_" + snapshot["payload_hash"],
        ):
            for name, field in [
                ("Recipient", "recipient"),
                ("Subject", "subject"),
                ("Plain-text body", "body"),
            ]:
                st.caption(name)
                # Streamlit removes a single surrounding newline. Preserve the signed body verbatim.
                st.code("\n" + snapshot[field] + "\n", language=None, wrap_lines=True)
            st.caption("Frozen evidence")
            st.code(
                json.dumps(
                    {
                        k: snapshot[k]
                        for k in (
                            "evidence",
                            "evidence_hash",
                            "limitations",
                            "query",
                            "retrieved_at",
                        )
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                language=None,
                wrap_lines=True,
            )
        if fresh["terminal"] == "awaiting_review":
            st.warning(
                "Read-only preview. Use the private CLI to approve, reject or request supported changes. Approval immediately attempts a real Gmail send. Recheck the version and hash there."
            )
            st.code(
                f"uv run --frozen medlynx review --run-id {UUID(fresh['run_id'])}", language=None
            )
    entry = service.delivery(fresh["run_id"])
    st.subheader("Delivery ledger", anchor=False)
    if entry:
        status = {
            "accepted": "Accepted by Gmail",
            "reserved": "Reserved · do not retry",
            "unknown": "Unknown outcome",
            "failed": "Definitive failure",
        }[entry["status"]]
        prose(status)
        prose(
            "Candidate-confirmed receipt · " + entry["receipt_confirmed_at"]
            if entry.get("receipt_confirmed_at")
            else "Inbox receipt unconfirmed."
        )
        table(
            "Ledger timestamps",
            ["Reserved", "Completed", "Reconciled", "Sent observation"],
            [
                [
                    entry[k]
                    for k in ("reserved_at", "completed_at", "reconciled_at", "sent_observation")
                ]
            ],
        )
        st.caption(
            "Provider acceptance does not prove receipt. Check Sent and inbox manually before recording observations with medlynx reconcile. Never resend on uncertainty."
        )
    else:
        st.caption("No delivery reservation for this run.")


def timings(run, timing):
    st.code(run["run_id"], language=None)
    calls = run.get("model_calls", [])
    totals(
        [
            ("calls", len(calls)),
            ("model retries", sum(c["attempt"] > 1 for c in calls)),
            ("revisions", max(0, len(run.get("history", [])) - 1)),
            ("terminal", label(run.get("terminal", "legacy"))),
        ]
    )
    if timing:
        st.caption(
            f"Local graph · {timing['ms']:,.2f} ms including checkpoint operations. Nested durations overlap."
        )
        table(
            "Recorded spans",
            ["Operation", "Start · UTC", "Duration (ms)"],
            [[s["name"], s["start_time"], s["ms"]] for s in timing["events"]],
        )
    else:
        st.caption(
            "Node timings unavailable for restored runs. Recorded visits follow in execution order."
        )
        prose(" → ".join(run.get("timeline", run.get("steps", []))))
    if calls:
        table(
            "Local inference",
            ["Record", "Task", "Attempt", "Outcome", "Duration (ms)"],
            [
                [c.get(k) for k in ("record_id", "task", "attempt", "outcome", "milliseconds")]
                for c in calls
            ],
        )
