"""Render cited drafts from included evidence. No interpretation of statistical significance."""

import re
from fractions import Fraction
from typing import Literal

from medlynx.models import Contract, Record, Result
from medlynx.screening import Decision

from .extraction import SMALL, matches, sentences

WORDS = [*SMALL, "twenty"]
NUMBER = r"(?:\d+|" + "|".join(WORDS) + r")"
COMPARATOR = r"(?:placebo|usual care|standard care|insulin|glipizide)"


class Counts(Contract):
    metformin_events: int
    metformin_n: int
    comparator_events: int
    comparator_n: int


class EvidenceRow(Contract):
    citation: str
    title: str
    url: str | None
    year: int
    design: str
    treatment: str
    comparator: str | None
    total: int
    outcome: str | None
    duration: str | None
    counts: Counts | None
    results: tuple[str, ...]
    limitations: tuple[str, ...]
    supporting_text: tuple[str, ...]


class Draft(Contract):
    source: Literal["synthetic", "pubmed"]
    rows: tuple[EvidenceRow, ...]
    synthesis: str
    limitations: tuple[str, ...]


def number(value):
    return int(value) if value.isdecimal() else WORDS.index(value.lower())


def event_counts(text: str, results: tuple[str, ...], comparator: str | None, total: int):
    """Require explicit arm labels, denominators and complete arithmetic consistency."""
    if not comparator:
        return None
    other = re.escape(comparator)
    sizes = set()
    for match in re.finditer(
        rf"metformin \((\d+) participants\) or {other} \((\d+) participants\)", text, re.IGNORECASE
    ):
        sizes.add(tuple(map(int, match.groups())))
    for n in re.findall(
        r"\b(\d+) (?:randomi[sz]ed |assigned )?to each (?:arm|group)", text, re.IGNORECASE
    ):
        sizes.add((int(n), int(n)))
    pairs = set()
    for row in results:
        explicit = re.search(
            rf"\b(\d+) (?:of|/) ?(\d+) participants assigned metformin and (\d+) (?:of|/) ?(\d+) assigned {other}\b",
            row,
            re.IGNORECASE,
        )
        if explicit:
            a, n, b, m = map(int, explicit.groups())
            sizes.add((n, m))
            pairs.add((a, b))
        for pattern in (
            rf"\b({NUMBER}) participants receiving metformin and ({NUMBER}) receiving {other}\b",
            rf"\b({NUMBER}) events occurred with metformin and ({NUMBER}) with {other}\b",
            rf"\b({NUMBER}) events in the metformin arm and ({NUMBER}) in the {other} arm\b",
        ):
            if hit := re.search(pattern, row, re.IGNORECASE):
                pairs.add(tuple(map(number, hit.groups())))
    if len(sizes) > 1 or any(n + m != total for n, m in sizes):
        raise ValueError("Inconsistent arm sizes")
    if not pairs or not sizes:
        return None
    if len(sizes) != 1 or len(pairs) != 1:
        raise ValueError("Ambiguous arm sizes or event counts")
    n, m = sizes.pop()
    a, b = pairs.pop()
    if n + m != total or not (0 <= a <= n and 0 <= b <= m and n > 0 and m > 0):
        raise ValueError("Inconsistent totals or out-of-range event count")
    return Counts(metformin_events=a, metformin_n=n, comparator_events=b, comparator_n=m)


def evidence_row(record: Record, decision: Decision) -> EvidenceRow:
    if decision.verdict != "Include" or decision.record_id != record.record_id:
        raise ValueError("Evidence is not included")
    text = record.abstract or ""
    parts = sentences(text)
    comparators = {
        m.lower()
        for m in re.findall(
            rf"\b(?:or|versus|vs\.?|with|receiving|assigned|and) ({COMPARATOR})\b",
            text,
            re.IGNORECASE,
        )
    }
    comparator = next(iter(comparators)) if len(comparators) == 1 else None
    outcomes = [
        o.quote for o in decision.observations if o.name == "cardiovascular" and o.value is True
    ]
    outcome = outcomes[0] if outcomes else None
    duration = re.search(
        r"\b\d+(?:\.\d+)?[- ](?:months?|weeks?|years?|days?)\b", outcome or "", re.IGNORECASE
    )
    results = tuple(
        s
        for s in parts
        if matches(
            r"\b(?:occurred|events in|reported fewer|reported more|hazard ratio|risk ratio|were observed|was observed|was reported|were reported)\b",
            s,
        )
        and matches(r"\b(?:events?|outcome|stroke|infarction|hazard ratio|risk ratio)\b", s)
    )
    limits = [
        s
        for s in parts
        if matches(
            r"\b(?:no confidence interval|not (?:described|reported|provided)|do(?:es)? not (?:describe|state|establish)|limitations?|incomplete)\b",
            s,
        )
    ]
    total = decision.value("sample_size")
    counts = event_counts(text, results, comparator, total)
    if not counts:
        limits.append("No independently resolved event counts for both arms.")
    return EvidenceRow(
        citation=record.record_id,
        title=record.title,
        url=record.url,
        year=record.publication_year,
        design="Human randomized trial",
        treatment="Metformin",
        comparator=comparator,
        total=total,
        outcome=outcome,
        duration=duration[0] if duration else None,
        counts=counts,
        results=results,
        limitations=tuple(limits),
        supporting_text=tuple(
            dict.fromkeys(o.quote for o in decision.observations if o.source == "abstract")
        ),
    )


def coverage(result: Result) -> tuple[str, ...]:
    notes = []
    if result.source == "pubmed":
        notes.append(
            f"Bounded PubMed search on {result.retrieved_at.date()}: {len(result.hits)} retrieved of {result.total_matches} matches. Coverage is limited."
        )
    if result.status == "partial" or (
        result.source == "synthetic" and result.total_matches != len(result.hits)
    ):
        notes.append("Incomplete retrieval. Only available records were screened.")
    if result.warnings:
        notes.append("Retrieval warnings are present. Inspect the search report.")
    return tuple(notes)


def summarize(
    source: str, included: list[tuple[Record, Decision]], *, retrieval: Result | None = None
) -> Draft:
    if any(r.source_type != source for r, _ in included):
        raise ValueError("Mixed evidence sources")
    rows = tuple(
        evidence_row(r, d) for r, d in sorted(included, key=lambda pair: pair[0].record_id)
    )
    if len({row.citation for row in rows}) != len(rows):
        raise ValueError("Duplicate citation")
    limits = ["Abstracts only. No pooling, causal inference or significance assessment."]
    if source == "synthetic":
        limits.append("Fictional assessment data. No clinical evidence.")
    if retrieval:
        limits.extend(coverage(retrieval))
    if not rows:
        return Draft(
            source=source,
            rows=(),
            synthesis="No eligible studies to summarize.",
            limitations=tuple(limits),
        )
    lines = []
    directions = set()
    for row in rows:
        c = row.counts
        if c:
            a = Fraction(c.metformin_events, c.metformin_n)
            b = Fraction(c.comparator_events, c.comparator_n)
            directions.add((a > b) - (a < b))
            lines.append(
                f"[{row.citation}] Events with metformin: {c.metformin_events}/{c.metformin_n} versus {c.comparator_events}/{c.comparator_n} with {row.comparator}."
            )
        elif row.results:
            lines.append(
                f"[{row.citation}] See reported results in the table. Arm counts remain unverified."
            )
        else:
            lines.append(f"[{row.citation}] No outcome result could be reliably extracted.")
    if {-1, 1} <= directions:
        lines.insert(
            0,
            "Findings were mixed. The observed event proportions went in opposite directions across trials.",
        )
    if all(
        any(matches(r"no confidence interval or p[ -]?value", s) for s in row.limitations)
        for row in rows
    ):
        lines.append("The cited abstracts report no confidence intervals or p-values.")
    lines.append("This summary does not establish benefit or harm.")
    return Draft(source=source, rows=rows, synthesis=" ".join(lines), limitations=tuple(limits))
