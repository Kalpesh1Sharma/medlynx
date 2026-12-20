"""Critic verdicts persisted alongside the exact draft examined."""

from typing import Literal

from pydantic import Field, model_validator

from .agents.summarizer import Draft
from .models import Contract, Text


class Finding(Contract):
    issue_id: Text
    severity: Literal["major", "critical"]
    affected: Text
    source_id: str | None = None
    evidence: tuple[str, ...] = ()
    explanation: Text
    correction: Text
    repairable: bool


class Review(Contract):
    status: Literal["verified", "revise", "blocked"]
    findings: tuple[Finding, ...]
    blocking: tuple[str, ...]

    @model_validator(mode="after")
    def consistent(self):
        ids = tuple(f.issue_id for f in self.findings)
        if self.blocking != ids or len(set(ids)) != len(ids):
            raise ValueError("Inconsistent blocking IDs")
        expected = (
            "verified"
            if not ids
            else "revise"
            if all(f.repairable for f in self.findings)
            else "blocked"
        )
        if self.status != expected:
            raise ValueError("Inconsistent verdict")
        return self


class Round(Contract):
    revision: int = Field(ge=0, le=2)
    draft: Draft
    review: Review
