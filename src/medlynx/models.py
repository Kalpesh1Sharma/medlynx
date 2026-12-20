"""Retrieval contracts. A search hit is not an eligibility decision."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(pattern=r"(?s)^.*\S.*$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Record(Contract):
    record_id: Text
    source_type: Literal["synthetic", "pubmed"]
    pmid: str | None
    title: Text
    publication_year: int | None = Field(ge=1000, le=9999)
    publication_types: tuple[Text, ...]
    abstract: Text | None
    publication_date: Text | None = None
    date_source: Text | None = None
    url: str | None = None
    doi: Text | None = None

    @model_validator(mode="after")
    def check_source(self):
        if self.source_type == "synthetic":
            if (
                self.pmid is not None
                or self.record_id.startswith("PMID:")
                or self.url is not None
                or not self.abstract
            ):
                raise ValueError("Invalid synthetic metadata")
        elif not (
            self.pmid
            and self.pmid.isascii()
            and self.pmid.isdecimal()
            and self.record_id == f"PMID:{self.pmid}"
            and self.url == f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"
        ):
            raise ValueError("Invalid PubMed identifier or URL")
        return self


class Dataset(Contract):
    dataset_name: Text
    description: Text
    usage: Text
    records: tuple[Record, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def require_index_metadata(self):
        # Undated evaluation records must be screenable, but the supplied RAG
        # corpus retains its original required publication metadata.
        if any(r.source_type == "synthetic" and r.publication_year is None for r in self.records):
            raise ValueError("Missing synthetic index year")
        return self


class Hit(Contract):
    record: Record
    rank: int = Field(gt=0)
    similarity: float | None = Field(default=None, allow_inf_nan=False)


class Result(Contract):
    source: Literal["synthetic", "pubmed"]
    query: Text
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status: Literal["ok", "empty", "partial", "failed"]
    hits: tuple[Hit, ...] = ()
    total_matches: int | None = Field(default=None, ge=0)
    limit: int = Field(gt=0)
    order: Text
    warnings: tuple[str, ...] = ()
    retries: int = Field(default=0, ge=0)
    translated_query: str | None = None
    index_version: str | None = None

    @model_validator(mode="after")
    def validate_hits(self):
        if any(h.record.source_type != self.source for h in self.hits):
            raise ValueError("Mixed evidence sources")
        if len({h.record.record_id for h in self.hits}) != len(self.hits):
            raise ValueError("Duplicate evidence")
        if self.status == "empty" and self.total_matches != 0:
            raise ValueError("Empty requires a verified zero count")
        if bool(self.hits) != (self.status in ("ok", "partial")):
            raise ValueError("Status inconsistent with hits")
        return self
