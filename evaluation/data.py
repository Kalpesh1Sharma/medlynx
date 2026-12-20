"""Load frozen fictional records without giving reference labels to the workflow."""

import json
from hashlib import sha256
from pathlib import Path

from medlynx.models import Hit, Record, Result

HASHES = {
    "development": "51e48392e8373774b612ef8e95499047701cc5d59cc6bc10ebef4b8cb0e25bc1",
    "heldout": "1c1e9da4d6466d32f32658851524c03928485b8dcbd17cde77fa58af9b55aa17",
}


def load(split):
    data = Path(__file__).with_name(split + ".json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != HASHES[split]:
        raise ValueError("Frozen reference set has changed")
    return json.loads(data)


def source(*cases):
    return Result(
        query="Fictional evaluation v1",
        source="synthetic",
        status="ok",
        order="fixture",
        total_matches=len(cases),
        limit=len(cases),
        hits=tuple(
            Hit(
                rank=i,
                record=Record(
                    record_id=c["id"],
                    title="Fictional study " + c["id"],
                    pmid=None,
                    source_type="synthetic",
                    publication_types=(),
                    publication_year=c["year"],
                    abstract=" ".join(c["sentences"]),
                ),
            )
            for i, c in enumerate(cases, 1)
        ),
    )
