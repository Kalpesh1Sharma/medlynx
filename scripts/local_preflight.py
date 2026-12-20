"""Run three invented cases on an already installed, pinned loopback model."""

import json
from types import SimpleNamespace

from medlynx.semantic import Comparison, LocalReader, ProviderError, Reading

CASES = [
    (
        "A randomized trial enrolled 67 adults with type 2 diabetes. We compared metformin with placebo. The primary endpoint was stroke.",
        Reading(design="randomized", total=67),
    ),
    (
        "This observational study followed adults with type 2 diabetes. Treatment was not randomized.",
        Reading(design="observational", total=None),
    ),
    (
        "Adults were randomized to metformin or placebo. Stroke occurred in 4 of 55 patients given placebo and 8 of 57 assigned metformin.",
        Comparison(metformin_events=8, comparator_events=4, role="compared"),
    ),
]


def run():
    reader = LocalReader()
    failures = 0
    for i, (abstract, expected) in enumerate(CASES):
        record = SimpleNamespace(record_id=f"example{i}", abstract=abstract)
        try:
            reader.read(
                record,
                "screen" if isinstance(expected, Reading) else "review",
                lambda answer, expected=expected: answer == expected,
            )
        except ProviderError:
            failures += 1
    print(json.dumps([call.model_dump() for call in reader.calls], indent=2))
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(run())
