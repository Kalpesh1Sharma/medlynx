"""Deterministic retrieval routing for an explicitly selected source."""

from datetime import UTC, datetime
from typing import Literal

import httpx

from medlynx.models import Result


def search(
    source: Literal["synthetic", "pubmed"],
    query: str,
    *,
    limit: int | None = None,
    recent: bool = False,
) -> Result:
    if not query.strip() or (limit is not None and limit < 1):
        raise ValueError("Provide a nonempty query and positive limit")
    if source == "synthetic":
        if recent:
            raise ValueError("--recent is only supported for PubMed")
        from medlynx.retrieval.embeddings import Encoder
        from medlynx.retrieval.synthetic import SyntheticIndex

        return SyntheticIndex(Encoder()).search(query, limit)
    if source != "pubmed":
        raise ValueError("Select synthetic or pubmed explicitly")
    from medlynx.retrieval.pubmed import PubMed, recent_query

    if recent:
        query = recent_query(query, datetime.now(UTC).date())
    with httpx.Client() as client:
        return PubMed(client).search(query, limit or 20)
