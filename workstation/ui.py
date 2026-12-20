"""Static presentation primitives. All variable text is escaped before HTML rendering."""

from html import escape

import streamlit as st


def e(value):
    return escape(str(value) if value is not None and value != "" else "—")


def prose(text):
    st.html(f'<div class="prose">{e(text)}</div>')


def tag(text):
    color = ""
    if text in ("Include", "Verified", "Accepted by Gmail", "Completed", "Confirmed"):
        color = "good"
    elif text in (
        "Needs Review",
        "Awaiting review",
        "Partial",
        "Revision requested",
        "Revision exhausted",
        "Unknown",
    ):
        color = "caution"
    elif text in ("Failed", "Blocked", "Rejected", "Critical", "Major"):
        color = "bad"
    return f'<span class="tag {color}">{e(text)}</span>'


def table(label, headers, rows, *, badges=(), wide=False):
    heading = "".join(f'<th scope="col">{e(h)}</th>' for h in headers)

    def cell(i, x):
        return tag(x) if i in badges else e(x)

    body = "".join(
        "<tr>" + "".join(f"<td>{cell(i, v)}</td>" for i, v in enumerate(row)) + "</tr>"
        for row in rows
    )
    width = "wide" if wide else ""
    st.html(
        f'<div class="scroll" tabindex="0" role="region" aria-label="{e(label)}"><table aria-label="{e(label)}" class="{width}"><thead><tr>{heading}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def totals(items):
    values = "".join(
        f'<div class="total"><b>{e(value)}</b>{e(name)}</div>' for name, value in items
    )
    st.html(f'<div class="totals">{values}</div>')


def title(name, caption):
    st.title(name, anchor=False)
    st.caption(caption)


def label(code):
    return {
        "revise": "Revision requested",
        "verified": "Verified",
        "accepted": "Accepted by Gmail",
        "no_eligible": "No eligible studies",
        "awaiting_review": "Awaiting review",
    }.get(code, str(code).replace("_", " ").capitalize())


def workflow(run=None, timing=None):
    steps = []
    for i, (key, name) in enumerate(
        [
            ("retrieve", "Search"),
            ("screen", "Eligibility"),
            ("summarize", "Summarizer"),
            ("critic", "Critic"),
        ],
        1,
    ):
        visited = run and key in run.get("timeline", run.get("steps", []))
        status = "Completed" if visited else "Not started"
        if visited:
            if key == "retrieve":
                status = {"ok": "Completed", "empty": "No results", "partial": "Partial"}.get(
                    run.get("retrieval", {}).get("status"), "Failed"
                )
                if run.get("terminal") == "partial":
                    status = "Partial"
            if key == "screen":
                unresolved = sum(d["verdict"] == "Needs Review" for d in run["decisions"])
                if unresolved:
                    status = f"Completed · {unresolved} for review"
            if key == "summarize" and run.get("status") == "draft_failed":
                status = "Failed"
            if key == "critic" and run.get("history"):
                status = label(run["history"][-1]["review"]["status"])
                if run["terminal"] == "revision_exhausted":
                    status = "Revision exhausted"
        ms = [s["ms"] for s in (timing or {}).get("events", []) if s["name"] == key]
        if ms:
            status += f" · {sum(ms):,.0f} ms"
        style = "done" if visited else ""
        steps.append(
            f'<div class="stage {style}"><i>0{i}</i><div><b>{name}</b><small>{e(status)}</small></div></div>'
        )
    st.html('<div class="steps">' + "".join(steps) + "</div>")
