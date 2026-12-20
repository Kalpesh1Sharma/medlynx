import json
import sys

import httpx
import pytest

from medlynx.agents.search import search
from medlynx.cli import main
from medlynx.retrieval import embeddings


@pytest.mark.parametrize(
    "source,query,recent",
    [("unexpected", "example", False), ("synthetic", "example", True), ("pubmed", " ", True)],
)
def test_invalid_route_never_connects(monkeypatch, source, query, recent):
    monkeypatch.setattr(httpx, "Client", lambda: pytest.fail("unexpected public search"))
    with pytest.raises(ValueError):
        search(source, query, recent=recent)


def test_cli_provider_failure(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["medlynx", "search", "--source", "pubmed", "--query", "public demo", "--recent"],
    )

    def reject(self, url, **kwargs):
        assert "public demo" in kwargs["params"]["term"] and "[dp]" in kwargs["params"]["term"]
        return httpx.Response(403, text="private payload")

    monkeypatch.setattr(httpx.Client, "get", reject)
    assert main() == 1
    text = capsys.readouterr().out
    assert "private payload" not in text
    output = json.loads(text)
    assert output["status"] == "failed" and output["warnings"] == ["esearch: HTTP 403"]


def test_invalid_local_model_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(embeddings, "MODEL_DIR", tmp_path)
    (tmp_path / "config.json").write_bytes(b"corrupt")
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: pytest.fail("unexpected model download"))
    with pytest.raises(ValueError, match="changed"):
        embeddings.prepare_model()
