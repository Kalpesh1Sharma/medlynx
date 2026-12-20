"""Run locally from the project root with uv run --frozen streamlit run app.py."""

from pathlib import Path
from uuid import uuid4

import streamlit as st

from medlynx.semantic import MODEL
from workstation import reports, results, service
from workstation.ui import label, prose, table, title, workflow

st.set_page_config(
    page_title="Medlynx · Clinical Evidence Intelligence",
    page_icon=":material/biotech:",
    layout="wide",
)
st.html(Path("workstation/style.css"))
state = st.session_state
state.setdefault("page", "Research")
state.setdefault("token", str(uuid4()))


def navigate(page):
    state.page = page


def enqueue(token, demo=False):
    # Consume each rendered submission token once, before any potentially long work.
    if token != state.token or state.get("job"):
        return
    state.token = str(uuid4())
    state.job = (
        ("synthetic", "rules", service.QUESTION, 5, False, True)
        if demo
        else (state.source, state.mode, state.question, state.get("limit", 5), state.prepare, False)
    )


def sidebar():
    with st.sidebar:
        st.html(
            """<div class="brand"><span class="mark" aria-hidden="true"></span><div><b>Medlynx</b><small>Clinical Evidence Intelligence</small></div></div>"""
        )
        for group, entries in [
            (
                "Workspace",
                [
                    ("Research", "search"),
                    ("Run history", "history"),
                    ("Human review", "fact_check"),
                ],
            ),
            (
                "Validation",
                [
                    ("Critic demo", "rule"),
                    ("Evaluation", "analytics"),
                    ("Observability", "account_tree"),
                ],
            ),
        ]:
            st.html(f'<div class="eyebrow navgroup">{group}</div>')
            for name, icon in entries:
                active = state.page == name or (state.page == "Results" and name == "Research")
                st.button(
                    name,
                    icon=f":material/{icon}:",
                    type="primary" if active else "tertiary",
                    width="stretch",
                    on_click=navigate,
                    args=(name,),
                )
        if state.get("active") and state.page != "Results":
            st.button(
                "Return to report",
                icon=":material/description:",
                on_click=navigate,
                args=("Results",),
                width="stretch",
            )
        st.html(
            '<div class="foot"><span class="dot"></span><b>Local workspace</b><br>Retrieve. Examine. Verify. Review.</div>'
        )


def research():
    title(
        "Research workspace",
        "Screen studies against the metformin and cardiovascular outcomes criteria for adults with type 2 diabetes.",
    )
    with st.container(border=True, key="setup"):
        st.text_area(
            "Research question", value=service.QUESTION, max_chars=500, key="question", height=96
        )
        left, right = st.columns(2, gap="medium")
        with left:
            source = st.selectbox(
                "Evidence source",
                list(service.SOURCES),
                format_func=service.SOURCES.get,
                key="source",
            )
            if source == "pubmed":
                st.caption(
                    "Live public records · fixed query over five years. Your question stays local."
                )
                st.number_input("Maximum records", min_value=1, max_value=100, value=5, key="limit")
            else:
                st.caption(
                    "Fictional assessment studies · local MiniLM search across the full corpus."
                )
        with right:
            mode = st.selectbox(
                "Execution mode", list(service.MODES), format_func=service.MODES.get, key="mode"
            )
            st.caption(
                "Deterministic screening and verification. No generative calls."
                if mode == "rules"
                else "Local Qwen adds a second reading. It can block a draft and adds latency."
            )
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            st.button(
                "Run analysis",
                icon=":material/play_arrow:",
                type="primary",
                on_click=enqueue,
                args=(state.token,),
                key="run_" + state.token,
            )
            st.checkbox(
                "Prepare a private review snapshot",
                key="prepare",
                help="Optional. Requires a configured self-recipient. No approval or sending in this interface.",
            )
    st.subheader("Analysis workflow", anchor=False)
    workflow()
    with st.expander("Local model and measured trade-offs", expanded=mode == "hybrid"):
        st.caption(f"Configured model · {MODEL} via local Ollama. Only hybrid runs use it.")
        if st.button("Check model availability"):
            st.info(
                "Pinned model available."
                if service.model_ready()
                else "Pinned model unavailable. Check Ollama and the local model digest."
            )
        try:
            a, b = [service.report("heldout-" + m)["metrics"] for m in ("rules", "hybrid")]
            prose(
                f"Held-out accuracy · rules {reports.pct(a['accuracy'])}, hybrid {reports.pct(b['accuracy'])}. Elapsed time · {reports.seconds(a['workflow_ms'])} and {reports.seconds(b['workflow_ms'])}. Hybrid blocked {b['terminal'].get('blocked', 0)} workflows."
            )
        except service.Notice as exc:
            st.warning(str(exc))
    st.caption(
        "Research demonstration only. A verified draft requires a separate human decision before any delivery."
    )


def demo():
    title("Critic demonstration", "Controlled fault · fictional corpus · rules only")
    st.subheader("Can a changed event count pass review?", anchor=False)
    prose(
        "The existing test fixture alters the first draft’s event count, adds an unsupported citation and claims a benefit. The real Critic checks the draft and can request a revision. Compare both drafts and the recorded findings after execution."
    )
    st.button(
        "Run revision demo",
        icon=":material/play_arrow:",
        type="primary",
        on_click=enqueue,
        args=(state.token, True),
        key="demo_" + state.token,
    )
    st.caption("No approval, Gmail or external tracing. The corrupted text is deliberately wrong.")


def open_run(ident, section="Screening"):
    run = service.restore(ident)
    state.active = run["run_id"]
    state.section = section
    state.page = "Results"
    st.rerun()


def history(review_only=False):
    title(
        "Human review" if review_only else "Run history",
        "Private snapshots and delivery history · read-only. Decisions stay in the CLI."
        if review_only
        else "Local SQLite checkpoints · latest saved state first. Opening a record does not replay it.",
    )
    rows = service.history()
    if review_only:
        rows = [r for r in rows if r["has_snapshot"]]
    if not rows:
        st.info(
            "No review checkpoints found."
            if review_only
            else "No saved runs yet. Start an analysis in Research."
        )
        return
    options = {r["id"]: f"{r['id'][:8]} · {r['time']} · {label(r['status'])}" for r in rows}
    with st.container(horizontal=True, vertical_alignment="bottom"):
        ident = st.selectbox("Saved run", list(options), format_func=options.get)
        if st.button("Inspect run", type="primary"):
            open_run(ident, "Review" if review_only else "Screening")
    table(
        "Local history",
        ["Run ID", "Saved · UTC", "Source", "Mode", "Last status"],
        [[r["id"][:8], r["time"], r["source"], r["mode"], label(r["status"])] for r in rows],
        badges=(4,),
    )
    if not review_only:
        with st.expander("Look up a full run ID"):
            key = st.text_input("Run ID", max_chars=36)
            if st.button("Open checkpoint"):
                open_run(key)


def result():
    run = service.restore(state.active)
    timing = state.get("timings", {}).get(state.active)
    terminal = run.get("terminal", run["status"])
    source = (
        "Fictional studies" if run["source"] == "synthetic" else "PubMed · bounded five-year search"
    )
    mode = service.MODES.get(run.get("mode"), "Legacy")
    if timing and timing["demo"]:
        source = "Controlled revision demo · " + source
    with st.container(
        horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
    ):
        st.title("Analysis report", anchor=False)
        st.button("New analysis", icon=":material/add:", on_click=navigate, args=("Research",))
    st.caption(f"{source}   /   {mode}   /   Run {state.active[:8]}")
    prose(run.get("question"))
    workflow(run, timing)
    if terminal in ("verified", "awaiting_review"):
        st.success(
            "Passed Critic checks · not clinically validated. "
            + (
                "Awaiting human review."
                if run.get("review")
                else "Analysis only. No approval or delivery."
            )
        )
    elif terminal in ("accepted", "rejected", "unknown", "approved") or run.get("delivery"):
        st.info(label(terminal) + " · See Review for the current delivery ledger.")
    else:
        st.warning(label(terminal) + " · " + run.get("detail", "Inspect the saved record."))
        if terminal == "failed":
            st.caption(
                "Check network access for PubMed or local model files and index locks for synthetic searches. A failed search cannot establish zero matches."
            )
    ret = run.get("retrieval", {})
    if ret.get("warnings"):
        prose("Source warnings · " + " · ".join(ret["warnings"]))
    if ret:
        with st.expander("Retrieval details"):
            prose(ret.get("query"))
            prose(
                f"{len(ret['hits'])} retrieved · {ret.get('total_matches', 'Unknown')} matches · {ret.get('retrieved_at', '')}"
            )
            if run["source"] == "pubmed":
                st.caption(
                    "Limited by indexing, relevance order and the selected record limit. This is not a systematic review."
                )
    views = {
        "Screening": results.screening,
        "Evidence": results.evidence,
        "Critic": results.critic,
        "Review": results.review,
        "Timings": lambda r: results.timings(r, timing),
    }
    section = st.segmented_control(
        "Report section",
        list(views),
        default=state.pop("section", "Screening"),
        required=True,
        key="report_" + state.active,
        label_visibility="collapsed",
    )
    views[section](run)


def main():
    sidebar()
    job = state.pop("job", None)
    if job:
        with st.spinner("Running the local workflow…", show_time=True):
            try:
                run, timing = service.start(*job)
            except service.Notice as exc:
                st.warning(str(exc))
                return demo() if job[-1] else research()
        state.setdefault("timings", {})[run["run_id"]] = timing
        open_run(run["run_id"], "Critic" if timing["demo"] else "Screening")
    {
        "Research": research,
        "Run history": history,
        "Human review": lambda: history(True),
        "Critic demo": demo,
        "Evaluation": reports.evaluation,
        "Observability": reports.traces,
        "Results": result,
    }[state.page]()


try:
    main()
except service.Notice as error:
    st.warning(str(error))
    if state.page in {"Research", "Critic demo"}:
        st.button("Return to workspace", on_click=navigate, args=(state.page,))
except Exception:  # noqa: BLE001 - never display raw provider, storage or configuration exceptions
    st.error(
        "This view could not be loaded. Check local storage and model setup, then inspect Run history before starting another run."
    )
