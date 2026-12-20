"""Inject an error into a real rules run and compare the saved review rounds."""

import json
from time import perf_counter

from medlynx.agents.summarizer import summarize
from medlynx.workflow import execute


def revision_builder():
    """Create an isolated one-shot fault for a single demonstration run."""
    first = True

    def corrupt_once(*args, **kwargs):
        nonlocal first
        draft = summarize(*args, **kwargs)
        if not first:
            return draft
        first = False
        row = draft.rows[0]
        counts = row.counts.model_copy(update={"metformin_events": 21})
        rows = (row.model_copy(update={"counts": counts}), *draft.rows[1:])
        prose = draft.synthesis.replace("12/120", "21/120") + " [BOGUS] Benefit is proven."
        return draft.model_copy(update={"rows": rows, "synthesis": prose})

    return corrupt_once


def demonstrate():
    start = perf_counter()
    run = execute(
        {
            "source": "synthetic",
            "question": "Which synthetic studies qualify under the screening rules?",
        },
        draft_builder=revision_builder(),
    )
    duration = round(1000 * (perf_counter() - start))
    assert run["terminal"] == "verified"
    assert run["timeline"].count("retrieve") == 1
    assert run["timeline"].count("screen") == 8
    assert [r["review"]["status"] for r in run["history"]] == ["revise", "verified"]
    assert "12/120" in run["draft"]["synthesis"] and "BOGUS" not in run["draft"]["synthesis"]
    assert execute(run_id=run["run_id"]) == run
    summary = {k: run[k] for k in ("mode", "run_id", "terminal", "timeline", "model_calls")}
    summary.update(duration_ms=duration, verified_readback=True)
    summary["decisions"] = {d["record_id"]: d["verdict"] for d in run["decisions"]}
    summary["history"] = [
        {
            "revision": item["revision"],
            "synthesis": item["draft"]["synthesis"],
            "first_row": item["draft"]["rows"][0]["counts"],
            "review": {
                **item["review"],
                "findings": [
                    {key: value for key, value in f.items() if key != "evidence"}
                    for f in item["review"]["findings"]
                ],
            },
        }
        for item in run["history"]
    ]
    return summary


if __name__ == "__main__":
    print(json.dumps(demonstrate(), indent=2))
