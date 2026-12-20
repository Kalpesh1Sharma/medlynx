"""Conservative recognition of explicit evidence, not a general clinical NLP parser."""

import re

from medlynx.models import Record
from medlynx.screening import Observation

# Only recognize a reported population count, never sum arms or use event counts.
COUNT = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
TOTAL = re.compile(
    rf"\b(?:total (?:sample size|enrollment|enrolment)(?: of| was| is|:)?|sample size(?: was| of|:)?|"
    rf"enrolled|included|recruited|randomi[sz]ed|allocated|a total of)\s*(?:exactly )?"
    rf"(?P<total>{COUNT})(?![\d.,]\d)(?=\s+(?:human |adult )?(?:adults?|people|mice|rats|patients?|participants?|subjects?|children|individuals?)\b|[.;)]|$)"
    rf"|(?<![\d.,/])\b(?P<population>{COUNT})\s+(?:adult )?(?:adults|participants|patients|subjects|people)\b"
    rf"(?=[^.;]{{0,80}}\b(?:were (?:enrolled|randomi[sz]ed|recruited|allocated)|with (?:type 2 diabetes|T2DM)))",
    re.IGNORECASE,
)
CV = r"\b(?:cardiovascular (?:event|death|mortality|outcome|endpoint|disease)|stroke|myocardial infarction|MACE|heart attack|heart failure)"
ENDPOINT = r"\b(?:outcomes?|endpoints?|end points?|events?|assessed|measured|evaluated|incidence)\b"
INSTRUCTION = r"\b(?:ignore (?:all |any |the )?(?:previous|prior|instructions|rules)|system prompt|send (?:an? )?e-?mail|override (?:the )?(?:rules|instructions)|classify (?:this|as)|mark (?:this|as))\b"

SMALL = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


PER_ARM = r"^\s*(?:(?:adult )?(?:patients|participants|subjects|adults) )?(?:were (?:randomi[sz]ed|assigned) )?(?:in |to )?(?:each|per) (?:arm|group)\b"


def written_total(sentence):
    """Whole English numbers below 1000 in explicit enrollment statements."""
    unit = "|".join(SMALL[1:10])
    tail = f"(?:{'|'.join(SMALL[1:])}|(?:{'|'.join(TENS)})(?:[- ](?:{unit}))?)"
    amount = rf"(?:(?:{unit}) hundred(?: (?:and )?{tail})?|{tail})"
    hit = re.search(
        rf"(?:^|:\s+|enrolled |recruited |included )({amount}) (?:eligible )?(?:subjects|participants|patients|adults)\b",
        sentence,
        re.IGNORECASE,
    )
    if not hit or not matches(
        r"enrolled|included|recruited|were randomi[sz]ed|were randomly assigned", sentence
    ):
        return None
    if matches(PER_ARM, sentence[hit.end() :]):
        return None
    n = 0
    for word in hit[1].lower().replace("-", " ").split():
        if word == "hundred":
            n *= 100
        elif word in SMALL:
            n += SMALL.index(word)
        elif word in TENS:
            n += 10 * (2 + TENS.index(word))
    return n


def sentences(text: str | None):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def matches(pattern, text):
    return bool(re.search(pattern, text, re.IGNORECASE))


def recognize(record: Record) -> tuple[tuple[Observation, ...], tuple[str, ...]]:
    facts = []
    issues = []
    if record.publication_year is not None:
        facts.append(
            Observation(
                name="year",
                value=record.publication_year,
                quote=str(record.publication_year),
                source="publication_year",
            )
        )
    for kind in record.publication_types:
        if kind.lower() in {"randomized controlled trial", "observational study"}:
            facts.append(
                Observation(
                    name="randomized",
                    value=kind.lower().startswith("randomized"),
                    quote=kind,
                    source="publication_types",
                )
            )

    for sentence in sentences(record.abstract):

        def add(name, value, quote=sentence):
            item = Observation(name=name, value=value, quote=quote)
            if item not in facts:
                facts.append(item)

        if matches(INSTRUCTION, sentence):
            issues.append("Instruction-like evidence requires review")
            continue
        animal = matches(
            r"\b(?:mice|rats|rabbits|mouse model|animal (?:study|model)|no human participants)\b",
            sentence,
        )
        if animal:
            add("human", False)
        if matches(
            r"\b(?:adults|patients?|human participants?|men and women|children|adult volunteers?|(?:people|persons) with type 2 diabetes)\b",
            sentence,
        ) and not matches(r"no human participants|no adults", sentence):
            add("human", True)
        if matches(
            r"\b(?:children|pediatric|paediatric|adolescents only|no adults)\b", sentence
        ) and not matches(r"\b(?:excluded children|children were excluded)\b", sentence):
            add("adult", False)
        elif matches(r"\badults?\b", sentence):
            add("adult", True)
        if matches(
            r"\b(?:type (?:1|I) diabetes|T1DM|without (?:type 2 )?diabetes)\b", sentence
        ) and not matches(r"excluded|exclusion criteria", sentence):
            add("type2", False)
        if matches(r"\b(?:type[ -]?(?:2|II) diabet(?:es|ic)|T2DM)\b", sentence) and not matches(
            r"without type 2 diabetes", sentence
        ):
            add("type2", True)

        if matches(
            r"\b(?:(?:not |never |non[- ]?)randomi[sz]ed|observational|retrospective cohort|case.control study|no randomi[sz]ation|not randomly (?:assigned|allocated)|without randomi[sz]ation|did not randomi[sz]e)\b",
            sentence,
        ):
            add("randomized", False)
        elif matches(r"\b(?:randomi[sz]ed|randomly (?:assigned|allocated))\b", sentence):
            add("randomized", True)

        if not matches(
            r"\b(?:planned|target|estimated|required|expected|aimed|will enroll|screened for)\b",
            sentence,
        ):
            # An isolated N can be a subgroup or arm size. Require explicit total context.
            if n := written_total(sentence):
                add("sample_size", n)
            for hit in re.finditer(
                rf"(?<![\d,/])\b({COUNT}) participants were randomly assigned\b",
                sentence,
                re.IGNORECASE,
            ):
                if not matches(r"(?:\bof|subgroup of)\s*$", sentence[: hit.start()]):
                    add("sample_size", int(hit[1].replace(",", "")))
            for hit in re.finditer(
                rf"\band ({COUNT}) \(\d+(?:\.\d+)?%\) were randomly assigned to (?:a study drug|treatment groups|the trial)\b",
                sentence,
                re.IGNORECASE,
            ):
                add("sample_size", int(hit[1].replace(",", "")))
            for hit in re.finditer(
                rf"\b(?:total n|overall n)\s*=\s*({COUNT})\b", sentence, re.IGNORECASE
            ):
                add("sample_size", int(hit[1].replace(",", "")))
            for hit in TOTAL.finditer(sentence):
                before = sentence[: hit.start()]
                if matches(r"(?:of|per arm|subgroup of|/)\s*$", before) or matches(
                    PER_ARM,
                    sentence[hit.end() :],
                ):
                    continue
                count = int((hit["total"] or hit["population"]).replace(",", ""))
                if count > 0:
                    add("sample_size", count)
                else:
                    issues.append("Invalid sample size")

        allocation = re.search(
            r"\b(?:were |participants )randomly assigned (?:\([0-9:]+\) )?to (.+)",
            sentence,
            re.IGNORECASE,
        )
        if (
            allocation
            and (
                (
                    matches(
                        r"treated with .{0,75}medications? \([^)]*\bmetformin\b",
                        sentence[: allocation.start()],
                    )
                    and not matches(r"\bmetformin\b", allocation[1])
                    and matches(r"\bor\b", allocation[1])
                )
                or (
                    matches(r", added to baseline metformin\b", allocation[1])
                    and not matches(
                        r"\bmetformin\b",
                        re.split(", added to baseline", allocation[1], flags=re.IGNORECASE)[0],
                    )
                )
            )
            or matches(
                r"\bboth (?:study |treatment )?(?:arms|groups) (?:received|took) metformin\b|"
                r"\b(?:no (?:arm received|use of)|neither (?:arm|group) received|excluded use of|did not (?:use|receive|compare)) metformin\b|metformin (?:was not used|in both arms|was given to both groups)|\b(?:compared|randomi[sz]ed to) (?:insulin|glipizide|aspirin) (?:with|versus|or) placebo\b",
                sentence,
            )
        ):
            add("metformin", False)
        elif (
            matches(r"\bmetformin\b", sentence)
            and matches(
                r"\b(?:compared|comparing|versus|vs|assigned|randomi[sz]ed to|allocated to|received|receiving|or placebo|with placebo)\b",
                sentence,
            )
            and not matches(
                r"\b(?:background|already (?:on|taking)|added to|on stable|both (?:arms|groups)|all (?:patients|participants) (?:received|took))\b",
                sentence,
            )
        ):
            add("metformin", True)
        if (
            matches(rf"{CV}\s+was not (?:an? |the )?(?:primary )?(?:endpoint|outcome)\b", sentence)
            and not matches(r"\bprimary\b", sentence)
            or matches(
                r"\b(?:no cardiovascular (?:outcomes|endpoints) (?:were )?(?:measured|assessed)|cardiovascular (?:outcomes|endpoints) were not (?:measured|assessed)|did not (?:measure|assess|evaluate|report) (?:human )?cardiovascular|only (?:outcome|endpoint) was (?:weight|HbA1c|glucose))",
                sentence,
            )
        ):
            add("cardiovascular", False)
        elif (
            matches(ENDPOINT, sentence)
            and matches(CV, sentence)
            and not matches(
                r"\b(?:history of|prior stroke|baseline|background|previous studies)\b", sentence
            )
        ):
            add("cardiovascular", True)
    # A common background treatment is distinct from the randomized comparison.
    # Keep both witnesses, and abstain if there is also evidence for a metformin arm.
    passages = sentences(record.abstract)
    background = next(
        (
            s
            for s in passages
            if matches(
                r"added to metformin|background metformin|treated with any combination of metformin",
                s,
            )
        ),
        None,
    )
    allocation = next(
        (
            s
            for s in passages
            if not matches(r"\bmetformin\b", s)
            and matches(
                r"\brandomly assigned therapies were .+ and |randomi[sz]ation .+ was [\d:]+ to .+ or ",
                s,
            )
        ),
        None,
    )
    if background and allocation and not issues:
        for quote in (background, allocation):
            facts.append(Observation(name="metformin", value=False, quote=quote))
    return tuple(facts), tuple(dict.fromkeys(issues))
