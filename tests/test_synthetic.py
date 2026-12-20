import json
import os

import pytest
from pydantic import ValidationError

from medlynx.models import Hit, Result
from medlynx.retrieval.embeddings import Encoder
from medlynx.retrieval.synthetic import DATASET, SyntheticIndex, load_records


def edit_dataset(tmp_path, edit):
    data = json.loads(DATASET.read_bytes())
    edit(data["records"])
    path = tmp_path / "copy.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_original_records_round_trip():
    originals = json.loads(DATASET.read_bytes())["records"]
    records, warnings = load_records(DATASET)
    assert len(records) == len(originals) == 8 and not warnings
    for item in originals:
        record = records[item["record_id"]]
        assert record.model_dump(mode="json", include=set(item)) == item
        assert record.source_type == "synthetic" and record.pmid is None


def test_duplicates(tmp_path):
    path = edit_dataset(tmp_path, lambda rows: rows.append(rows[0]))
    records, warnings = load_records(path)
    assert len(records) == 8 and warnings
    path = edit_dataset(tmp_path, lambda rows: rows.append(dict(rows[0], title="Another study")))
    with pytest.raises(ValueError, match="Conflicting"):
        load_records(path)


@pytest.mark.parametrize(
    "changes",
    [
        {"pmid": "123"},
        {"abstract": "  "},
        {"publication_year": "2019"},
        {"source_type": "pubmed"},
        {"unrecognized": True},
    ],
)
def test_reject_invalid_dataset(tmp_path, changes):
    path = edit_dataset(tmp_path, lambda rows: rows[0].update(changes))
    with pytest.raises(ValidationError):
        load_records(path)


def test_source_isolation():
    record = next(iter(load_records(DATASET)[0].values()))
    with pytest.raises(ValidationError, match="Mixed"):
        Result(
            source="pubmed",
            query="example",
            status="ok",
            limit=1,
            order="relevance",
            hits=(Hit(record=record, rank=1),),
        )


@pytest.mark.model
@pytest.mark.skipif(
    os.getenv("MEDLYNX_TEST_MODEL") != "1", reason="opt in to actual CPU embeddings"
)
def test_real_ranking_and_persistence(tmp_path):
    encoder = Encoder()
    directory = tmp_path / "store"
    index = SyntheticIndex(encoder, directory=directory)
    build = index.build()
    assert build["created"] and build["dimension"] == 384 and build["records"] == 8
    assert 0 < max(build["tokens"].values()) <= build["limit"] == 256
    rodent = "experimental cardiac injury in rodents"
    routine = "retrospective data from patients prescribed treatment in routine practice"
    all_hits = index.search(rodent)
    assert all_hits.hits[0].record.record_id == "SYN005"
    assert {hit.record.record_id for hit in all_hits.hits} == set(index.ids)
    assert [h.rank for h in all_hits.hits] == list(range(1, 9))
    scores = [h.similarity for h in all_hits.hits]
    assert scores == sorted(scores, reverse=True) and scores[0] > scores[-1]
    top = index.search(routine, 1)
    assert top.hits[0].record.record_id == "SYN007" and len(top.hits) == 1
    reopened = SyntheticIndex(encoder, directory=directory)
    assert not reopened.build()["created"]
    assert reopened.search(rodent).hits == all_hits.hits
    other = SyntheticIndex(encoder, directory=tmp_path / "rebuilt")
    assert other.build()["version"] == build["version"]
    rebuilt = other.search(rodent)
    assert [h.record for h in rebuilt.hits] == [h.record for h in all_hits.hits]
    assert [h.similarity for h in rebuilt.hits] == pytest.approx(scores, abs=1e-5)
    changed = edit_dataset(tmp_path, lambda rows: rows[0].update(title="New metadata"))
    updated = SyntheticIndex(encoder, changed, directory)
    assert updated.version != index.version and updated.build()["created"]
    assert updated.records[index.ids[0]].title == "New metadata"
    with pytest.raises(ValueError, match="truncate"):
        index.search("word " * 300)
    long_dataset = edit_dataset(tmp_path, lambda rows: rows[0].update(abstract="word " * 300))
    with pytest.raises(ValueError, match="truncate"):
        SyntheticIndex(encoder, long_dataset, directory)
    with pytest.raises(ValueError):
        index.search(" ")
    with pytest.raises(ValueError):
        index.search(rodent, 0)
