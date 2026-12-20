"""One point per complete abstract. Only identifiers link scores back to evidence."""

from contextlib import closing
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from medlynx.models import Dataset, Hit, Result

from .embeddings import MODEL, REVISION, Encoder

DATASET = Path("requirements/synthetic_clinical_abstracts.json")
INDEX = Path(".medlynx/qdrant")


def load_records(path: Path):
    dataset = Dataset.model_validate_json(path.read_bytes())
    records = {}
    duplicates = set()
    for record in dataset.records:
        key = record.record_id
        if record.source_type != "synthetic":
            raise ValueError("Only synthetic records belong in this index")
        if key in records:
            if records[key] != record:
                raise ValueError(f"Conflicting records for {key}")
            duplicates.add(key)
        records[key] = record
    return records, tuple(f"Duplicate collapsed: {k}" for k in sorted(duplicates))


class SyntheticIndex:
    def __init__(self, encoder: Encoder, dataset: Path = DATASET, directory: Path = INDEX):
        self.records, self.warnings = load_records(dataset)
        self.encoder = encoder
        self.directory = directory
        self.ids = sorted(self.records)
        self.texts = [self.records[k].abstract for k in self.ids]
        self.tokens = dict(zip(self.ids, encoder.lengths(self.texts), strict=True))
        content = "\n".join(self.records[k].model_dump_json() for k in self.ids)
        config = f"v1:{MODEL}:{REVISION}:{encoder.dimension}:cosine"
        self.version = sha256(f"{config}\n{content}".encode()).hexdigest()
        self.collection = "synthetic_" + self.version

    def _ensure(self, client: QdrantClient) -> bool:
        if client.collection_exists(self.collection):
            if client.count(self.collection, exact=True).count == len(self.ids):
                return False
            # A previous build stopped before it persisted all points.
            client.delete_collection(self.collection)
        vectors = self.encoder.encode(self.texts)
        client.create_collection(
            self.collection,
            vectors_config=models.VectorParams(
                size=self.encoder.dimension, distance=models.Distance.COSINE
            ),
        )
        client.upsert(
            self.collection,
            points=[
                models.PointStruct(
                    id=str(uuid5(NAMESPACE_URL, "medlynx:synthetic:" + key)),
                    vector=vector.tolist(),
                    payload=self.records[key].model_dump(exclude={"abstract"}, mode="json"),
                )
                for key, vector in zip(self.ids, vectors, strict=True)
            ],
            wait=True,
        )
        return True

    def build(self):
        with closing(QdrantClient(path=str(self.directory))) as client:
            created = self._ensure(client)
            count = client.count(self.collection, exact=True).count
            if count != len(self.ids):
                raise ValueError("Incomplete index")
        return {
            "created": created,
            "records": count,
            "version": self.version,
            "model": MODEL,
            "revision": REVISION,
            "dimension": self.encoder.dimension,
            "limit": self.encoder.limit,
            "tokens": self.tokens,
            "warnings": self.warnings,
        }

    def search(self, query: str, k: int | None = None) -> Result:
        if not query.strip() or (k is not None and k < 1):
            raise ValueError("Provide a nonempty query and positive limit")
        query_vector = self.encoder.encode([query])[0]
        with closing(QdrantClient(path=str(self.directory))) as client:
            self._ensure(client)
            points = client.query_points(
                self.collection, query=query_vector.tolist(), limit=len(self.ids), with_payload=True
            ).points
        scores = []
        for point in points:
            key = (point.payload or {}).get("record_id")
            if key not in self.records or str(point.id) != str(
                uuid5(NAMESPACE_URL, "medlynx:synthetic:" + key)
            ):
                raise ValueError("Index identifier mismatch")
            scores.append((key, point.score))
        if sorted(key for key, _ in scores) != self.ids:
            raise ValueError("Index coverage mismatch")
        scores.sort(key=lambda item: (-item[1], item[0]))
        hits = tuple(
            Hit(record=self.records[key], rank=i, similarity=score)
            for i, (key, score) in enumerate(scores[:k], 1)
        )
        return Result(
            source="synthetic",
            query=query,
            status="ok",
            hits=hits,
            total_matches=len(self.ids),
            limit=k or len(self.ids),
            order="cosine desc, record_id asc",
            index_version=self.version,
            warnings=self.warnings,
        )
