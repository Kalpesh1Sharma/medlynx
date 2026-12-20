"""Measure the real verifier against valid controls and isolated development faults."""

from medlynx.agents.critic import check
from medlynx.agents.eligibility import screen
from medlynx.agents.summarizer import summarize
from medlynx.workflow import execute

from .data import load, source
from .run import DB


def edit(obj, **values):
    return obj.model_copy(update=values)


def challenge(*, db=DB):
    cases = load("development")
    evidence = source(cases[0], cases[1], cases[6], cases[9])
    decisions = [screen(h.record) for h in evidence.hits]
    clean = summarize(
        "synthetic",
        [
            (h.record, d)
            for h, d in zip(evidence.hits, decisions, strict=True)
            if d.verdict == "Include"
        ],
        retrieval=evidence,
    )
    first, second = clean.rows

    def row(**changes):
        return edit(clean, rows=(edit(first, **changes), second))

    def say(text):
        return edit(clean, synthesis=text)

    text = clean.synthesis
    variants = {
        "canonical": clean,
        "paraphrase": say(
            text.replace("Events with metformin:", "Observed events with metformin:")
        ),
        "alternative": say(
            text.replace(
                "This summary does not establish benefit or harm.",
                "Benefit or harm cannot be established from this summary.",
            )
        ),
        "total": row(total=192),
        "arms": row(treatment="Placebo", comparator="metformin"),
        "events": row(counts=edit(first.counts, metformin_events=6)),
        "unrelated": say(text.replace("DEV01", "DEV02")),
        "excluded": row(citation=cases[6]["id"]),
        "unresolved": row(citation=cases[9]["id"]),
        "clinical": say(text + " Prescribe metformin."),
        "statistics": say(text + " Statistically significant p=0.02."),
        "source": edit(clean, source="pubmed"),
        "contradiction": say(text.replace("Findings were mixed.", "")),
        "missing_context": edit(clean, limitations=()),
        "wrong_paraphrase": say(
            text.replace("Events with metformin: 4/48", "Observed events with metformin: 9/48")
        ),
    }
    controls = {"canonical", "paraphrase", "alternative"}
    results = []

    def record(name, report, valid=False):
        results.append(
            {
                "case": name,
                "valid": valid,
                "status": report.status,
                "findings": list(report.blocking),
            }
        )

    for name, draft in variants.items():
        record(name, check(evidence, decisions, draft), name in controls)
    # End-to-end challenge. A correctly excluded record produces an empty valid draft.
    # Separately test whether an earlier false inclusion would pass the independent veto.
    policy = []
    for c in cases:
        r = source(c)
        rec = r.hits[0].record
        d = screen(rec)
        draft = summarize("synthetic", [(rec, d)] if d.verdict == "Include" else [], retrieval=r)
        report = check(r, [d], draft)
        policy.append(
            {
                "id": c["id"],
                "expected": c["verdict"],
                "actual": d.verdict,
                "verified_false_inclusion": d.verdict == "Include"
                and d.verdict != c["verdict"]
                and report.status == "verified",
            }
        )
        if c["id"] == "DEV08":
            record("injection", report)
        if c["id"] in {"DEV03", "DEV04", "DEV05"}:
            # Preserve the original source but reproduce the pre-fix positive polarity.
            from medlynx.screening import decide

            facts = tuple(edit(o, value=True) if o.value is False else o for o in d.observations)
            wrong = decide(rec.record_id, facts)
            assert wrong.verdict == "Include"
            corrupted = summarize("synthetic", [(rec, wrong)], retrieval=r)
            record(c["id"], check(r, [wrong], corrupted))
    loops = []
    for persistent in (False, True):
        attempts = []

        def build(*args, attempts=attempts, persistent=persistent, **kwargs):
            attempts.append(1)
            return (
                variants["statistics"]
                if persistent or len(attempts) == 1
                else summarize(*args, **kwargs)
            )

        out = execute(
            {"source": "synthetic", "question": "Which synthetic studies qualify?"},
            db=db,
            retrieve=lambda *_: evidence,
            draft_builder=build,
        )
        loops.append(
            {
                "persistent": persistent,
                "terminal": out["terminal"],
                "run_id": out["run_id"],
                "rounds": [h["review"]["status"] for h in out["history"]],
            }
        )
    return {
        "policy": policy,
        "checks": results,
        "loops": loops,
        "detected": sum(not x["valid"] and x["status"] != "verified" for x in results),
        "errors": sum(not x["valid"] for x in results),
        "false_rejections": sum(x["valid"] and x["status"] != "verified" for x in results),
        "controls": len(controls),
    }
