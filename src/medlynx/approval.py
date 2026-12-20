"""Build a self-addressed, immutable review from a verified checkpoint."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from .agents.summarizer import Counts, Draft
from .models import Contract, Result
from .reviews import Round

CHANGE_LIMIT = 2
Source = Literal["synthetic", "pubmed"]


def address(value: str) -> str:
    # One conservative ASCII mailbox. No display names or address lists.
    if (
        len(value) > 254
        or not re.fullmatch(
            r"[a-zA-Z0-9_+%-]+(?:\.[a-zA-Z0-9_+%-]+)*@"
            r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}",
            value,
        )
        or len(value.split("@")[0]) > 64
    ):
        raise ValueError("Invalid self address")
    return value


def self_address(root: Path) -> str:
    try:
        return address((root / "private/self.txt").read_text(encoding="ascii"))
    except (OSError, ValueError):
        raise ValueError("Configure your own address with configure-self first") from None


def digest(value) -> str:
    data = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class Reference(Contract):
    citation: str = Field(pattern=r"^[A-Za-z0-9_.:-]{1,96}$")
    year: int
    url: str | None
    total: int
    comparator: str | None
    counts: Counts | None
    duration: str | None
    limitations_count: int


class Payload(Contract):
    run_id: UUID
    approval_id: UUID
    version: int = Field(ge=1, le=CHANGE_LIMIT + 1)
    recipient: str
    subject: str
    body: str
    evidence: tuple[Reference, ...] = Field(min_length=1)
    limitations: tuple[str, ...]
    critic: Literal["verified"]
    source: Source
    query: str
    retrieved_at: datetime
    created_at: datetime
    evidence_hash: str
    detailed: bool


class Snapshot(Payload):
    payload_hash: str

    @model_validator(mode="after")
    def integrity(self):
        address(self.recipient)
        if not re.fullmatch(r"[ -~]{1,150}", self.subject):
            raise ValueError("Invalid subject")
        if self.payload_hash != digest(self.model_dump(mode="json", exclude={"payload_hash"})):
            raise ValueError("Review hash mismatch")
        return self


class Reply(Contract):
    action: Literal["approve", "reject", "changes", "scope"]
    approval_id: UUID
    version: int
    payload_hash: str
    source: Source | None = None
    limit: int | None = Field(default=None, ge=1, le=100)

    def validate_for(self, snapshot: Snapshot):
        if (self.approval_id, self.version, self.payload_hash) != (
            snapshot.approval_id,
            snapshot.version,
            snapshot.payload_hash,
        ):
            raise ValueError("Stale or mismatched review")
        if self.action == "scope":
            if not self.source or self.limit is None:
                raise ValueError("Select a source and a search limit")
        elif self.source is not None or self.limit is not None:
            raise ValueError("Unexpected scope change")


def create(state, run_id, recipient, *, previous: Snapshot | None = None) -> Snapshot:
    draft = Draft.model_validate_json(state["draft_json"])
    last = Round.model_validate_json(state["history_json"][-1])
    result = Result.model_validate_json(state["retrieval_json"])
    if (
        last.review.status != "verified"
        or last.draft != draft
        or state["status"] != "draft"
        or result.status != "ok"
        or draft.source != state["source"]
        or result.source != draft.source
        or not draft.rows
    ):
        raise ValueError("A complete Critic-verified draft is required")
    evidence = tuple(
        Reference(
            citation=r.citation,
            year=r.year,
            url=r.url,
            total=r.total,
            comparator=r.comparator,
            counts=r.counts,
            duration=r.duration,
            limitations_count=len(r.limitations),
        )
        for r in draft.rows
    )
    version = state["version"]
    detailed = state["detailed"]
    approval_id = previous.approval_id if previous else uuid4()
    subject = f"Medlynx {draft.source} report v{version} [{approval_id}]"
    # Keep full abstracts, original sentences, titles and user text local.
    lines = [
        f"Medlynx | {draft.source} | version {version}",
        "Fixed scope: metformin and cardiovascular outcomes in adults with type 2 diabetes.",
        "",
        draft.synthesis,
        "",
        "Evidence",
        "Citation | Year | Total | Metformin events | Comparator events | Comparator"
        + (" | Follow-up | Recorded caveats" if detailed else ""),
    ]
    for row in evidence:
        c = row.counts
        fields = [
            f"[{row.citation}]",
            str(row.year),
            str(row.total),
            f"{c.metformin_events}/{c.metformin_n}" if c else "unresolved",
            f"{c.comparator_events}/{c.comparator_n}" if c else "unresolved",
            row.comparator or "unknown",
        ]
        if detailed:
            fields += [row.duration or "unknown", str(row.limitations_count)]
        lines.append(" | ".join(fields))
        if row.url:
            lines.append(row.url)
    lines.extend(
        [
            "",
            "Limitations",
            *draft.limitations,
            "Study-specific limitations and supporting passages are retained locally.",
        ]
    )
    body = "\n".join(lines) + "\n"
    if not re.fullmatch(r"[\x20-\x7e\n]+", body):
        raise ValueError("Unsafe message characters")
    payload = Payload(
        run_id=UUID(run_id),
        approval_id=approval_id,
        version=version,
        recipient=address(recipient),
        subject=subject,
        body=body,
        evidence=evidence,
        limitations=draft.limitations,
        critic="verified",
        source=result.source,
        query=result.query,
        retrieved_at=result.retrieved_at,
        created_at=previous.created_at if previous else datetime.now(UTC),
        evidence_hash=digest(
            {
                k: state[k]
                for k in (
                    "question",
                    "source",
                    "mode",
                    "limit",
                    "retrieval_json",
                    "decisions_json",
                    "draft_json",
                    "history_json",
                    "calls_json",
                )
            }
        ),
        detailed=detailed,
    )
    return Snapshot(**payload.model_dump(), payload_hash=digest(payload.model_dump(mode="json")))


def checked(state, run_id, root):
    saved = Snapshot.model_validate_json(state["snapshot_json"])
    if saved != create(state, run_id, self_address(root), previous=saved):
        raise ValueError("Reviewed content or recipient changed. Start a new verified review.")
    return saved
