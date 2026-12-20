"""Summaries derived exclusively from the reduced assessment artifacts."""

from decimal import ROUND_HALF_UP, Decimal

import streamlit as st

from .service import report
from .ui import label, prose, table, title, totals


def seconds(ms):
    return str((Decimal(str(ms)) / 1000).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) + " s"


def pct(n):
    return f"{n:.2%}" if n is not None else "Undefined"


def evaluation():
    title(
        "Evaluation",
        "Recorded Phase 6 results · AI-authored reference annotations, awaiting candidate review. No clinical validation.",
    )
    split = st.segmented_control(
        "Evaluation set",
        ["Held-out", "Development", "Original corpus", "Live sample", "Critic challenge"],
        default="Held-out",
        required=True,
        label_visibility="collapsed",
    )
    if split == "Original corpus":
        original = report("original")
        st.subheader("Fictional assessment studies", anchor=False)
        table(
            "Original classifications",
            ["Study", "Verdict"],
            sorted(original["decisions"].items()),
            badges=(1,),
        )
        prose(original["synthesis"])
        return
    if split == "Live sample":
        live = report("pubmed")
        st.subheader("PubMed · saved sample", anchor=False)
        prose(live["retrieved_at"])
        totals(
            [
                ("matches", live["total_matches"]),
                ("screened", len(live["records"])),
                ("terminal", label(live["terminal"])),
                ("elapsed", seconds(live["ms"])),
            ]
        )
        table(
            "PubMed sample",
            ["PMID", "Year", "Title", "Verdict"],
            [[r["pmid"], r["publication_year"], r["title"], r["verdict"]] for r in live["records"]],
            badges=(3,),
        )
        st.caption("Bounded five-year search. Results may change on a new live request.")
        return
    if split == "Critic challenge":
        st.subheader("Development challenge", anchor=False)
        values = []
        for stage in ["before", "after"]:
            x = report("critic-" + stage)
            values.append(
                [
                    stage.capitalize(),
                    f"{x['detected']} / {x['errors']}",
                    f"{x['false_rejections']} / {x['controls']}",
                ]
            )
        table(
            "Critic development challenge",
            ["Stage", "Faults detected", "Valid controls rejected"],
            values,
        )
        st.caption(
            "Targeted development improvements. These checks do not estimate performance on unseen studies."
        )
        return
    prefix = "heldout" if split == "Held-out" else "development"
    reports = {k: report(prefix + "-" + k.lower()) for k in ("Rules", "Hybrid")}
    st.subheader(split + " classification", anchor=False)
    values = []
    workflow = []
    for mode, x in reports.items():
        m = x["metrics"]
        inc = m["class_metrics"]["Include"]
        n = sum(v["correct"] for v in m["class_metrics"].values())
        values.append(
            [
                mode,
                f"{n} / {m['n']}",
                pct(m["accuracy"]),
                f"{m['macro_f1']:.4f}",
                pct(inc["precision"]),
                pct(inc["recall"]),
            ]
        )
        workflow.append(
            [
                mode,
                seconds(m["workflow_ms"]),
                m["attempts"],
                m["retries"],
                *(m["terminal"].get(k, 0) for k in ["verified", "no_eligible", "blocked"]),
            ]
        )
    table(
        "Classification",
        ["Mode", "Correct", "Accuracy", "Macro F1", "Include precision", "Include recall"],
        values,
    )
    st.subheader("Workflow completion", anchor=False)
    table(
        "End-to-end workflows",
        ["Mode", "Time", "LLM calls", "Retries", "Verified", "No eligible", "Blocked"],
        workflow,
    )
    st.caption(
        "Each record ran separately. Correct classification can still lead to a blocked report. Model agreement cannot establish eligibility."
    )
    mode = st.radio("Inspect mode", list(reports), horizontal=True)
    selected = reports[mode]
    m = selected["metrics"]
    left, right = st.columns(2)
    with left:
        st.subheader("Confusion matrix", anchor=False)
        st.caption("Reference labels down the left · predictions across the top")
        table(
            "Confusion matrix",
            ["Reference", *m["labels"]],
            [[l, *v] for l, v in zip(m["labels"], m["expected_by_actual"], strict=True)],
        )
    with right:
        st.subheader("Field extraction", anchor=False)
        fields = m["correct_fields"]
        st.caption(
            f"{sum(fields.values())} of {len(fields) * m['n']} field values matched the reference."
        )
        table(
            "Extraction",
            ["Field", "Matched", "Accuracy"],
            [[k, v, pct(v / m["n"])] for k, v in fields.items()],
        )
    errors = [r for r in selected["results"] if r["expected"] != r["actual"]]
    if errors:
        st.subheader("Classification errors", anchor=False)
        reasons = {
            "HOLD07": "Mixed ages without a separate adult subgroup. The rule treated the population as pediatric.",
            "HOLD20": "The recognizer missed lottery assignment as evidence of randomization.",
        }
        table(
            "Observed errors",
            ["Case", "Reference", "Prediction", "Outcome", "Investigation"],
            [
                [x["id"], x["expected"], x["actual"], label(x["terminal"]), reasons.get(x["id"])]
                for x in errors
            ],
        )


def traces():
    title(
        "Observability",
        "Private LangSmith readback · saved Phase 6 evidence. Opening this page makes no tracing requests.",
    )
    data = report("external")
    st.subheader("Provider verification", anchor=False)
    for x in data["traces"]:
        with st.container(border=True):
            st.subheader(f"{x['mode'].capitalize()} · {label(x['status'])}", anchor=False)
            st.code(x["trace_id"], language=None)
            totals(
                [
                    ("spans checked", x["spans_checked"]),
                    ("local time", seconds(x["duration_ms"])),
                    ("revisions", x["revisions"]),
                    ("retries", x["retries"]),
                    ("terminal", label(x["terminal"])),
                ]
            )
            prose(
                f"Critic findings by round · {x['critic_findings']}     Initial read HTTP {x['initial_readback_http']} · follow-up HTTP {x['follow_up_http']}"
            )
            with st.expander("Agent and tool counts"):
                table("Confirmed child spans", ["Operation", "Count"], x["child_counts"].items())
    st.caption(
        "The revision was briefly unavailable during indexing. Authenticated reads later confirmed every span without resubmission."
    )
    prose(
        "In the private AWS US dashboard open Tracing → Projects → "
        + data["project"]
        + " and match the root IDs. Keep sharing disabled."
    )
    with st.expander("Separate local preview runs · measured spans"):
        for row in report("local-traces"):
            st.code(row["run_id"], language=None)
            table(
                "Local preview",
                ["Span", "Duration (ms)", "Error category"],
                [
                    [s["name"], s["outputs"]["duration_ms"], s.get("error")]
                    for s in row["trace"]["spans"]
                ],
            )
