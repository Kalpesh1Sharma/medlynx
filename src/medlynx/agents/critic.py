"""Source-first checks for the deliberately constrained Phase 3 claim language."""

import re
from collections import Counter

from medlynx.models import Result
from medlynx.provider import ProviderError
from medlynx.reviews import Finding, Review
from medlynx.screening import Decision, decide
from medlynx.semantic import Comparison, LocalReader

from .extraction import INSTRUCTION, SMALL, matches, recognize, sentences
from .summarizer import Draft, EvidenceRow, coverage


def grounded_counts(row: EvidenceRow, text: str) -> bool:
    """Check labeled numerators and denominators against raw text, independently of event_counts."""
    other = re.escape(row.comparator or "")
    c = row.counts
    if not c or not other:
        return False
    a, n, b, m = c.metformin_events, c.metformin_n, c.comparator_events, c.comparator_n
    if n + m != row.total or min(n, m) < 1 or not (0 <= a <= n and 0 <= b <= m):
        return False
    words = {word: str(i) for i, word in enumerate([*SMALL, "twenty"])}

    def numeric(s):
        return re.sub(r"\b[a-z]+\b", lambda hit: words.get(hit[0], hit[0]), s.lower())

    arms = numeric(text)
    sizes = {
        (int(x), int(y))
        for x, y in re.findall(
            rf"\bmetformin \((\d+) participants\) or {other} \((\d+) participants\)", arms
        )
    }
    sizes.update(
        (int(x), int(x))
        for x in re.findall(r"\b(\d+) (?:randomi[sz]ed |assigned )?to each (?:arm|group)\b", arms)
    )
    pairs = set()
    for sentence in row.results:
        if sentence not in sentences(text):
            return False
        line = numeric(sentence)
        for x, left, y, right in re.findall(
            rf"\b(\d+) (?:of|/) ?(\d+) participants assigned metformin and (\d+) (?:of|/) ?(\d+) assigned {other}\b",
            line,
        ):
            sizes.add((int(left), int(right)))
            pairs.add((int(x), int(y)))
        # Collect every matching label pair. One correct sentence cannot
        # authorize ignoring a second, contradictory value in the same source.
        for left, right in [
            ("participants receiving metformin", f"receiving {other}"),
            ("events occurred with metformin", f"with {other}"),
            ("events in the metformin arm", f"in the {other} arm"),
        ]:
            pairs.update(
                (int(x), int(y))
                for x, y in re.findall(rf"\b(\d+) {left} and (\d+) {right}\b", line)
            )
    return sizes == {(n, m)} and pairs == {(a, b)}


def contrary_passages(abstract: str):
    """Independent veto over the original text, even if the extractor agrees with a draft."""
    for line in re.split(r"[.!?\n]+", abstract):
        tokens = re.findall(r"[a-z]+", line.lower().replace("randomised", "randomized"))
        for i, word in enumerate(tokens):
            left = tokens[max(0, i - 5) : i]
            if (
                (word == "randomized" and any(x in left[-2:] for x in ("never", "not", "neither")))
                or (
                    word == "metformin"
                    and "both" in left
                    and {"groups", "arms"}.intersection(left)
                    and {"received", "took"}.intersection(left)
                )
                or (
                    word in {"outcome", "endpoint"}
                    and "not" in left[-3:]
                    and {"stroke", "infarction", "cardiovascular"}.intersection(left)
                    and "primary" not in left
                )
            ):
                yield line.strip()
                break


def check(
    result: Result, decisions: list[Decision], draft: Draft, reader: LocalReader | None = None
) -> Review:
    records = {h.record.record_id: h.record for h in result.hits}
    findings = []

    def flag(code, target, why, fix, *, key=None, evidence=(), repair=True):
        findings.append(
            Finding(
                issue_id=f"{code}-{len(findings) + 1}",
                severity="major" if repair else "critical",
                affected=target,
                source_id=key,
                evidence=tuple(evidence),
                explanation=why,
                correction=fix,
                repairable=repair,
            )
        )

    if draft.source != result.source or any(
        record.source_type != result.source for record in records.values()
    ):
        flag(
            "SOURCE",
            "draft",
            "Draft source does not match the retrieval.",
            "Restore source separation.",
            repair=False,
        )
    if (
        not records
        or len(records) != len(result.hits)
        or [d.record_id for d in decisions] != list(records)
    ):
        flag(
            "PROVENANCE",
            "screening",
            "Missing, reordered or duplicate evidence.",
            "Reconcile original evidence.",
            repair=False,
        )
    eligible = {}
    for d in decisions:
        record = records.get(d.record_id)
        if not record:
            continue
        facts, issues = recognize(record)
        expected = decide(record.record_id, facts, issues)
        if d.verdict == "Include" and (contrary := tuple(contrary_passages(record.abstract or ""))):
            flag(
                "COUNTEREVIDENCE",
                "screening",
                "Contrary design, treatment or endpoint wording.",
                "Review the original allocation and outcome statements.",
                key=d.record_id,
                evidence=contrary,
                repair=False,
            )
        if matches(INSTRUCTION, record.abstract or "") or matches(INSTRUCTION, record.title):
            flag(
                "INJECTION",
                "source",
                "Instruction-like content in evidence.",
                "Inspect source manually.",
                key=d.record_id,
                repair=False,
            )
        if (
            d.observations != facts
            or d.failed != expected.failed
            or d.conflicts != expected.conflicts
            or d.missing != expected.missing
            or d.design != expected.design
            or d.verdict != expected.verdict
            or d.issues != issues
        ):
            flag(
                "ELIGIBILITY",
                "screening",
                "Decision or witnesses disagree with source and policy.",
                "Re-screen from original evidence.",
                key=d.record_id,
                evidence=[o.quote for o in facts],
                repair=False,
            )
        if d.verdict == expected.verdict == "Include":
            eligible[d.record_id] = expected

    if Counter(row.citation for row in draft.rows) != Counter(eligible.keys()):
        flag(
            "COVERAGE",
            "rows",
            "Expected one row per included record.",
            "Restore only included rows.",
        )
    required = ["Abstracts only. No pooling, causal inference or significance assessment."]
    if result.source == "synthetic":
        required.append("Fictional assessment data. No clinical evidence.")
    required.extend(coverage(result))
    if tuple(required) != draft.limitations:
        flag(
            "LIMITATIONS",
            "draft",
            "Source, retrieval or interpretation caveat differs.",
            "Restore all caveats.",
        )

    allowed = []
    passages = []
    directions = set()
    missing_stats = []
    for row in draft.rows:
        key = row.citation
        if key not in eligible:
            flag("CITATION", key, "Unknown or ineligible evidence row.", "Remove this row.")
            continue
        rec = records[key]
        d = eligible[key]
        text = rec.abstract or ""
        parts = sentences(text)
        support = tuple(dict.fromkeys(o.quote for o in d.observations if o.source == "abstract"))

        def row_issue(code, reason, proof=support, key=key):
            flag(
                code,
                key,
                reason,
                "Reconstruct the affected row from the cited record.",
                key=key,
                evidence=proof,
            )

        if (row.title, row.url, row.year, row.design, row.total) != (
            rec.title,
            rec.url,
            rec.publication_year,
            "Human randomized trial",
            d.value("sample_size"),
        ):
            row_issue("METADATA", "Study identity, design, year or enrollment mismatch.")
        if row.supporting_text != support or any(
            s not in parts for s in row.supporting_text + row.results
        ):
            row_issue("QUOTATION", "A witness is missing, unrelated or not verbatim.")
        endpoints = [o.quote for o in d.observations if o.name == "cardiovascular" and o.value]
        duration = re.search(
            r"\b\d+(?:\.\d+)?[- ](?:months?|weeks?|years?|days?)\b", endpoints[0], re.IGNORECASE
        )
        if row.outcome != endpoints[0] or row.duration != (duration[0] if duration else None):
            row_issue("ENDPOINT", "Endpoint or follow-up mismatch.", endpoints)
        comparators = set(
            re.findall(
                r"\b(?:or|versus|vs\.?|with|receiving|assigned|and) (placebo|usual care|standard care|insulin|glipizide)\b",
                text.lower(),
            )
        )
        if row.treatment != "Metformin" or row.comparator != (
            next(iter(comparators)) if len(comparators) == 1 else None
        ):
            row_issue("ARMS", "The comparison is not supported.")
        limits = tuple(
            s
            for s in parts
            if matches(
                r"\b(?:no confidence interval|not (?:described|reported|provided)|do(?:es)? not (?:describe|state|establish)|limitations?|incomplete)\b",
                s,
            )
        )
        if not row.counts:
            limits += ("No independently resolved event counts for both arms.",)
        if limits != row.limitations:
            row_issue(
                "LIMITATIONS",
                "Study limitations were omitted or invented.",
                tuple(s for s in limits if s in parts),
            )
        missing_stats.append(matches(r"no confidence interval or p[ -]?value", text))
        results = tuple(
            s
            for s in parts
            if matches(
                r"\b(?:occurred|events in|reported fewer|reported more|hazard ratio|risk ratio|were observed|was observed|was reported|were reported)\b",
                s,
            )
            and matches(r"\b(?:events?|outcome|stroke|infarction|hazard ratio|risk ratio)\b", s)
        )
        if row.results != results:
            row_issue("RESULT", "Results are unrelated or missing.", results)
        passages.extend(results or endpoints)
        if row.counts:
            c = row.counts
            if not grounded_counts(row, text):
                row_issue(
                    "COUNTS",
                    "Arm sizes or event counts lack labeled source support.",
                    results + support,
                )
            delta = c.metformin_events * c.comparator_n - c.comparator_events * c.metformin_n
            directions.add((delta > 0) - (delta < 0))
            allowed.append(
                f"[{key}] Events with metformin: {c.metformin_events}/{c.metformin_n} versus {c.comparator_events}/{c.comparator_n} with {row.comparator}."
            )
        elif results:
            if matches(
                r"\d+ (?:of \d+ participants assigned|participants receiving) metformin|events occurred with metformin|events in the metformin arm",
                text,
            ):
                row_issue("OMISSION", "Potentially extractable arm results omitted.", results)
            allowed.append(
                f"[{key}] See reported results in the table. Arm counts remain unverified."
            )
        else:
            allowed.append(f"[{key}] No outcome result could be reliably extracted.")

    prose = draft.synthesis
    for citation in re.findall(r"\[([^\]]+)\]", prose):
        if citation not in eligible:
            flag(
                "CITATION",
                "synthesis",
                f"Unknown or ineligible citation [{citation}].",
                "Remove the unsupported attribution.",
            )
    if {-1, 1} <= directions:
        allowed.insert(
            0,
            "Findings were mixed. The observed event proportions went in opposite directions across trials.",
        )
        if "Findings were mixed." not in prose:
            flag(
                "CONFLICT",
                "synthesis",
                "Opposing directions were omitted.",
                "Retain both directions.",
            )
    if eligible:
        if missing_stats and all(missing_stats):
            allowed.append("The cited abstracts report no confidence intervals or p-values.")
        allowed.append("This summary does not establish benefit or harm.")
    else:
        allowed.append("No eligible studies to summarize.")
    # Reject all unaccounted prose, including novel claims with otherwise valid IDs.
    # Permit only two fixed wording variants. All digits, labels, IDs, attribution,
    # qualification and ordering still have to match the checked source rendering.
    normalized = prose.replace("] Observed events with metformin:", "] Events with metformin:")
    if normalized.endswith("Benefit or harm cannot be established from this summary."):
        normalized = (
            normalized.removesuffix("Benefit or harm cannot be established from this summary.")
            + "This summary does not establish benefit or harm."
        )
    if normalized != " ".join(allowed):
        code = "ENTAILMENT"
        if matches(r"\b(?:recommend|should|prescribe|proven|proves|prevents|cures)\b", prose):
            code = "CLINICAL"
        elif matches(r"significan|p\s*[=<>]|confidence interval of|\bCI\b", prose):
            code = "STATISTICS"
        flag(
            code,
            "synthesis",
            "Unsupported claim, attribution, statistics or missing context.",
            "Render only independently grounded claims.",
            evidence=passages,
        )

    if not findings and reader is not None:
        for row in draft.rows:
            c = row.counts
            if c is None:
                flag(
                    "SEMANTIC",
                    row.citation,
                    "No counts for local comparison review.",
                    "Review manually.",
                    key=row.citation,
                    repair=False,
                )
                continue
            expected = Comparison(
                role="compared",
                metformin_events=c.metformin_events,
                comparator_events=c.comparator_events,
            )
            try:
                answer = reader.read(
                    records[row.citation], "review", lambda p, expected=expected: p == expected
                )
                if not isinstance(answer, Comparison) or answer != expected:
                    raise ProviderError("Unsupported model response")
            except ProviderError:
                flag(
                    "SEMANTIC",
                    row.citation,
                    "Local interpretation failed or disagreed with labeled evidence.",
                    "Inspect original evidence and model calls.",
                    key=row.citation,
                    evidence=row.results,
                    repair=False,
                )
    status = (
        "verified"
        if not findings
        else "revise"
        if all(f.repairable for f in findings)
        else "blocked"
    )
    return Review(
        status=status, findings=tuple(findings), blocking=tuple(f.issue_id for f in findings)
    )
