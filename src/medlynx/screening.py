"""Assessment policy. Only validated observations reach these comparisons."""

from typing import Literal

from pydantic import model_validator

from .models import Contract, Text

FieldName = Literal[
    "human", "adult", "type2", "randomized", "metformin", "cardiovascular", "sample_size", "year"
]


class Observation(Contract):
    name: FieldName
    value: bool | int
    quote: Text
    source: Literal["abstract", "publication_year", "publication_types"] = "abstract"

    @model_validator(mode="after")
    def validate_kind(self):
        numeric = self.name in ("year", "sample_size")
        if numeric != (type(self.value) is int):
            raise ValueError("Observation type does not match its field")
        return self


class Decision(Contract):
    record_id: str
    design: str | None
    verdict: Literal["Include", "Exclude", "Needs Review"]
    observations: tuple[Observation, ...]
    failed: tuple[str, ...]
    missing: tuple[str, ...]
    conflicts: tuple[str, ...]
    issues: tuple[str, ...]
    model_attempts: int = 0

    def value(self, name):
        values = {o.value for o in self.observations if o.name == name}
        return next(iter(values)) if len(values) == 1 else None


RULES = {
    "human": "Animal or non-human study",
    "adult": "Outside adult population",
    "type2": "Outside type 2 diabetes population",
    "randomized": "Non-randomized design",
    "metformin": "Metformin is not a treatment comparison",
    "cardiovascular": "Outside cardiovascular outcomes",
    "sample_size": "Reported total must exceed 50",
    "year": "Published before 2015",
}


def decide(
    record_id: str, observations: tuple[Observation, ...], issues=(), attempts=0
) -> Decision:
    missing, conflicts, failed = [], [], []
    for name, reason in RULES.items():
        values = {item.value for item in observations if item.name == name}
        if not values:
            missing.append(name)
        elif len(values) > 1:
            conflicts.append(name)
        else:
            value = next(iter(values))
            if name == "sample_size":
                passes = value > 50
            elif name == "year":
                passes = value >= 2015
            else:
                passes = value is True
            if not passes:
                failed.append(f"{name}: {reason} ({value})")
    verdict = "Include"
    if failed:
        verdict = "Exclude"
    elif missing or conflicts or issues:
        verdict = "Needs Review"
    design = None
    if "randomized" not in missing and "randomized" not in conflicts:
        evidence = [o for o in observations if o.name == "randomized"]
        design = "Randomized" if evidence[0].value else "Non-randomized"
        if not evidence[0].value and any(
            "observational" in o.quote.lower() or "retrospective cohort" in o.quote.lower()
            for o in evidence
        ):
            design = "Observational"
    return Decision(
        record_id=record_id,
        design=design,
        verdict=verdict,
        observations=observations,
        missing=tuple(missing),
        conflicts=tuple(conflicts),
        failed=tuple(failed),
        issues=tuple(issues),
        model_attempts=attempts,
    )
