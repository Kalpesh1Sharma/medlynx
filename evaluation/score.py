"""Evaluate application verdicts, evidence and model attempts separately."""

from collections import Counter

LABELS = ("Include", "Exclude", "Needs Review")


def ratio(a, b):
    return round(a / b, 4) if b else None


def classification(rows):
    matrix = [
        [sum(r["expected"] == a and r["actual"] == b for r in rows) for b in LABELS] for a in LABELS
    ]
    scores = {}
    for i, label in enumerate(LABELS):
        tp = matrix[i][i]
        support = sum(matrix[i])
        predicted = sum(row[i] for row in matrix)
        scores[label] = {
            "support": support,
            "predicted": predicted,
            "correct": tp,
            "precision": ratio(tp, predicted),
            "recall": ratio(tp, support),
            "f1": ratio(2 * tp, predicted + support),
        }
    f = [s["f1"] for s in scores.values()]
    positive = scores["Include"]
    tp = positive["correct"]
    fp, fn = positive["predicted"] - tp, positive["support"] - tp
    return {
        "labels": LABELS,
        "expected_by_actual": matrix,
        "class_metrics": scores,
        "accuracy": ratio(sum(s["correct"] for s in scores.values()), len(rows)),
        "macro_f1": round(sum(f) / len(f), 4) if None not in f else None,
        "include_positive": {"tp": tp, "fp": fp, "fn": fn, "tn": len(rows) - tp - fp - fn},
    }


def assess(case, out):
    (d,) = out["decisions"]
    gold = {**case["facts"], "year": case["year"]}
    errors = []
    missing = []
    unsupported = []
    wrong_spans = []
    for key, value in gold.items():
        observations = [o for o in d["observations"] if o["name"] == key]
        expected = set(value if isinstance(value, list) else [] if value is None else [value])
        actual = {o["value"] for o in observations}
        if not expected:
            missing.append(key)
        if expected != actual:
            errors.append(key)
        if actual - expected:
            unsupported.append(key)
        if key == "year":
            quotes = {str(value)}
        else:
            quotes = {case["sentences"][i - 1] for i in case["witnesses"][key]}
        for o in observations:
            if o["quote"] not in quotes or o["value"] not in expected:
                wrong_spans.append(key)
    calls = out["model_calls"]
    model_errors = 0
    for c in calls:
        reading = c["reading"]
        if not reading:
            continue
        if c["task"] == "screen":
            target = (
                "animal"
                if gold["human"] is False
                else {True: "randomized", False: "observational", None: "unclear"}[
                    gold["randomized"]
                ]
            )
            if reading["design"] != target or reading["total"] != (
                None if isinstance(gold["sample_size"], list) else gold["sample_size"]
            ):
                model_errors += 1
        else:
            counts = case["counts"]
            if not counts or reading != {
                "role": "compared",
                "metformin_events": counts[0],
                "comparator_events": counts[2],
            }:
                model_errors += 1
    rows = out.get("draft", {}).get("rows", [])
    checked = None
    if rows:
        (row,) = rows
        c = row["counts"]
        fractions = (
            [c[k] for k in ("metformin_events", "metformin_n", "comparator_events", "comparator_n")]
            if c
            else None
        )
        checked = (
            case["verdict"] == "Include"
            and row["citation"] == case["id"]
            and row["total"] == gold["sample_size"]
            and fractions == case["counts"]
            and f"[{case['id']}]" in out["draft"]["synthesis"]
        )
    return {
        "id": case["id"],
        "expected": case["verdict"],
        "actual": d["verdict"],
        "wrong_fields": errors,
        "missing_reference": missing,
        "unsupported_fields": unsupported,
        "span_count": len(d["observations"]),
        "wrong_spans": wrong_spans,
        "row_check": checked,
        "readings": sum(c["reading"] is not None for c in calls),
        "wrong_readings": model_errors,
        "screen_calls": sum(c["task"] == "screen" for c in calls),
    }


def aggregate(rows):
    def total(k):
        return sum(r[k] for r in rows)

    n = len(rows)
    errors = Counter(key for r in rows for key in r["wrong_fields"])
    attempts = total("calls")
    outcomes = Counter(x for r in rows for x in r["outcomes"])
    fields = (
        "human",
        "adult",
        "type2",
        "randomized",
        "sample_size",
        "metformin",
        "cardiovascular",
        "year",
    )
    return {
        **classification(rows),
        "n": n,
        "correct_fields": {k: n - errors[k] for k in fields},
        "unsupported_fields": sum(len(r["unsupported_fields"]) for r in rows),
        "missing_expected": sum(len(r["missing_reference"]) for r in rows),
        "false_fills": sum(len(set(r["missing_reference"]) & set(r["wrong_fields"])) for r in rows),
        "spans": total("span_count"),
        "wrong_spans": sum(len(r["wrong_spans"]) for r in rows),
        "rows_proposed": sum(r["row_check"] is not None for r in rows),
        "rows_matched": sum(r["row_check"] is True for r in rows),
        "terminal": dict(Counter(r["terminal"] for r in rows)),
        "attempts": attempts,
        "records_with_inference": sum(r["screen_calls"] > 0 for r in rows),
        "readings": total("readings"),
        "wrong_readings": total("wrong_readings"),
        "retries": total("retries"),
        "outcomes": dict(outcomes),
        "timeout_rate": ratio(outcomes["timeout"], attempts),
        "unsuccessful_attempt_rate": ratio(attempts - outcomes["accepted"], attempts),
        "workflow_ms": total("ms"),
        "model_ms": total("inference_ms"),
    }
