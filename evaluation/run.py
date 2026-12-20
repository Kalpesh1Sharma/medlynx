"""Bounded replay cases. No review or delivery options are exposed."""

import json
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from medlynx.metrics import measure
from medlynx.semantic import DIGEST, MODEL
from medlynx.workflow import execute

from .data import HASHES, load, source

QUESTION = "Which synthetic studies qualify under the screening rules?"
PUBLIC = "Which recent PubMed trials investigate metformin and cardiovascular outcomes in adults with type 2 diabetes?"
OUTPUT = Path(".medlynx/evaluation")
DB = Path(".medlynx/assessment.sqlite")


def metadata(dataset, mode):
    git = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False
    )
    code = sha256()
    for path in sorted([*Path("src/medlynx").rglob("*.py"), *Path("evaluation").glob("*.py")]):
        code.update(path.as_posix().encode())
        code.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "git_base": git.stdout.strip() or None,
        "source_sha256": code.hexdigest(),
        "dataset": dataset,
        "version": HASHES.get(dataset)
        or ("v1" if dataset != "live-pubmed" else "rolling-five-year"),
        "mode": mode,
        "model": {
            "tag": MODEL,
            "digest": DIGEST,
            "temperature": 0,
            "seed": 42,
            "context": 2048,
            "max_tokens": 96,
            "attempt_limit": 2,
        }
        if mode == "hybrid"
        else None,
        "revision_budget": 2,
    }


def save(name, artifact):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / f"phase6-{name}.json"
    path.write_text(
        json.dumps(artifact, indent=2, ensure_ascii=True, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(path, flush=True)


def run(mode, *, public=False, **kwargs):
    with measure() as spans:
        start = datetime.now(UTC).isoformat()
        clock = perf_counter()
        out = execute(
            {
                "source": "pubmed" if public else "synthetic",
                "question": PUBLIC if public else QUESTION,
                "mode": mode,
                "limit": 5,
            },
            db=DB,
            **kwargs,
        )
        elapsed = round((perf_counter() - clock) * 1000)
        end = datetime.now(UTC).isoformat()
    return out, {"start_time": start, "end_time": end, "ms": elapsed, "spans": spans}


def brief(out, t):
    calls = out["model_calls"]
    return {
        "run_id": out["run_id"],
        "terminal": out["terminal"],
        "ms": t["ms"],
        "retrieval_ms": sum(s["ms"] for s in t["spans"] if s["name"] == "retrieve"),
        "inference_ms": sum(c["milliseconds"] for c in calls),
        "calls": len(calls),
        "retries": sum(c["attempt"] > 1 for c in calls),
        "outcomes": [c["outcome"] for c in calls],
        "findings": [h["review"]["blocking"] for h in out["history"]],
    }


def live():
    data = metadata("live-pubmed", "hybrid")
    data["model"]["context"] = 4608
    out, t = run("hybrid", public=True)
    result = out.get("retrieval", {})
    data.update(
        brief(out, t),
        question=PUBLIC,
        requested=5,
        **{
            k: result.get(k)
            for k in ("query", "retrieved_at", "total_matches", "status", "warnings")
        },
        retrieval_retries=result.get("retries"),
        records=[],
    )
    for h, d in zip(result.get("hits", []), out["decisions"], strict=True):
        r = h["record"]
        data["records"].append(
            {
                **{
                    k: r[k]
                    for k in ("pmid", "title", "publication_date", "publication_year", "url")
                },
                "abstract_bytes": len((r["abstract"] or "").encode()),
                "verdict": d["verdict"],
                "failed": d["failed"],
                "missing": d["missing"],
                "conflicts": d["conflicts"],
                "issues": d["issues"],
                "model_attempts": d["model_attempts"],
                "witnesses": [
                    {
                        "field": o["name"],
                        "value": o["value"],
                        "source": o["source"],
                        "offset": r["abstract"].find(o["quote"])
                        if o["source"] == "abstract"
                        else None,
                    }
                    for o in d["observations"]
                ],
            }
        )
    data["checks"] = verify_citations(result)
    save("pubmed", data)
    print(out["terminal"], result.get("status"), len(data["records"]), data["calls"])
    if (
        result.get("status") != "ok"
        or out["terminal"] not in ("verified", "no_eligible")
        or not all(c["refetch_match"] for c in data["checks"])
    ):
        raise SystemExit(1)


def verify_citations(result):
    from time import sleep

    from medlynx.agents.search import search

    hits = result.get("hits", [])
    if not hits:
        return []
    sleep(0.5)
    query = " OR ".join(h["record"]["pmid"] + "[uid]" for h in hits)
    repeated = search("pubmed", query, limit=len(hits))
    records = {h.record.pmid: h.record for h in repeated.hits}
    verified = []
    for h in hits:
        r = h["record"]
        other = records.get(r["pmid"])
        verified.append(
            {
                "pmid": r["pmid"],
                "refetch_match": bool(
                    other
                    and other.abstract
                    and all(
                        getattr(other, key) == r[key]
                        for key in ("pmid", "title", "publication_date", "url", "abstract")
                    )
                ),
            }
        )
    return verified


def original():
    data = metadata("assessment", "rules")
    out, t = run("rules")
    data.update(
        brief(out, t),
        decisions={d["record_id"]: d["verdict"] for d in out["decisions"]},
        synthesis=out.get("draft", {}).get("synthesis"),
    )
    save("original", data)


def benchmark(split, mode):
    from .score import aggregate, assess

    data = metadata(split, mode)
    results = []
    for case in load(split):
        evidence = source(case)
        out, t = run(mode, retrieve=lambda *_, evidence=evidence: evidence)
        results.append({**brief(out, t), **assess(case, out)})
        print(case["id"], out["terminal"], len(out["model_calls"]), flush=True)
    data.update(results=results, metrics=aggregate(results))
    save(split + "-" + mode, data)
    if mode == "hybrid" and not data["metrics"]["attempts"]:
        raise SystemExit("No model attempts. Check local configuration.")
