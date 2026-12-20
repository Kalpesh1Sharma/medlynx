"""Screen one record. A model can flag uncertainty but cannot bypass the rules."""

from medlynx.models import Record
from medlynx.provider import Extractor, verify_proposals
from medlynx.screening import Decision, decide

from .extraction import recognize


def screen(record: Record, provider: Extractor | None = None) -> Decision:
    facts, issues = recognize(record)
    baseline = decide(record.record_id, facts, issues)
    # A model cannot safely supply facts without a recognized witness.
    if provider is None or baseline.verdict != "Include":
        return baseline
    issues, attempts = verify_proposals(provider, record.abstract, facts)
    return decide(record.record_id, facts, issues, attempts)
