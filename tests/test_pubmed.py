"""Controlled HTTP responses except the explicitly opt-in live test."""

import os
from datetime import date

import httpx
import pytest

from medlynx.retrieval.pubmed import PubMed, recent_query


# Artificial test data. No network request uses these records.
def article(key="100", title="Example", abstract=True):
    text = (
        '<Abstract><AbstractText Label="RESULTS">x <i>and</i> y.</AbstractText><AbstractText>Next.</AbstractText></Abstract>'
        if abstract
        else ""
    )
    return f"""<PubmedArticle><MedlineCitation><PMID>{key}</PMID><Article>
    <ArticleTitle>{title} <b>title</b>.</ArticleTitle>
    <Journal><JournalIssue><PubDate><MedlineDate>2020 Winter</MedlineDate></PubDate></JournalIssue></Journal>
    <PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>
    {text}</Article></MedlineCitation>
    <PubmedData><ArticleIdList><ArticleId IdType="doi">test/doi</ArticleId></ArticleIdList></PubmedData></PubmedArticle>"""


def search_response(*ids):
    return httpx.Response(
        200,
        json={
            "esearchresult": {
                "count": str(len(ids)),
                "idlist": list(ids),
                "querytranslation": "example[All Fields]",
            }
        },
    )


def fetch_response(*records):
    return httpx.Response(200, text="<PubmedArticleSet>" + "".join(records) + "</PubmedArticleSet>")


def execute(*replies):
    calls = []
    sleeps = []

    def handler(request):
        response = replies[len(calls)]
        calls.append(request)
        if isinstance(response, Exception):
            raise response
        return response

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = PubMed(client, sleep=sleeps.append).search("example")
    return result, calls, sleeps


def test_preserve_order_metadata_and_missing_abstract():
    result, calls, _ = execute(
        search_response("200", "100"), fetch_response(article(), article("200", abstract=False))
    )
    assert calls[0].url.path.endswith("esearch.fcgi") and calls[1].url.params["id"] == "200,100"
    assert calls[0].extensions["timeout"]["connect"] == 5
    assert result.status == "ok" and result.total_matches == 2
    assert result.hits[0].record.abstract is None and "PMID:200" in result.warnings[0]
    record = result.hits[1].record
    assert record.record_id == "PMID:100" and record.source_type == "pubmed"
    assert record.abstract == "RESULTS: x and y.\nNext."
    assert record.title == "Example title." and record.publication_year == 2020
    assert record.publication_date == "2020 Winter"
    assert record.url == "https://pubmed.ncbi.nlm.nih.gov/100/"
    assert record.doi == "test/doi" and record.publication_types == ("Journal Article",)
    assert result.translated_query == "example[All Fields]"


def test_no_matches():
    result, calls, _ = execute(search_response())
    assert result.status == "empty" and len(calls) == 1 and result.total_matches == 0


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("example"),
        httpx.Response(503),
        httpx.Response(429, headers={"Retry-After": "2"}),
    ],
)
def test_retry_transient(failure):
    result, calls, sleeps = execute(failure, search_response("100"), fetch_response(article()))
    assert result.status == "ok" and result.retries == 1 and len(calls) == 3
    assert max(sleeps) >= 1
    if isinstance(failure, httpx.Response) and failure.status_code == 429:
        assert max(sleeps) >= 2


def test_retry_exhaustion():
    result, calls, _ = execute(*[httpx.Response(503) for _ in range(3)])
    assert result.status == "failed" and result.retries == 2 and len(calls) == 3
    assert "exhausted" in result.warnings[0] and result.total_matches is None


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(400),
        httpx.Response(403),
        httpx.Response(200, text="invalid"),
        httpx.Response(200, json={"esearchresult": {"errorlist": {"fieldsnotfound": ["bad"]}}}),
        httpx.Response(429, headers={"Retry-After": "90"}),
    ],
)
def test_permanent_or_deferred(response, monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", "test-secret")
    result, calls, _ = execute(response)
    assert result.status == "failed" and len(calls) == 1
    assert "test-secret" not in result.model_dump_json()


def test_missing_and_duplicate_records():
    result, calls, _ = execute(
        search_response("100", "200", "100"), fetch_response(article(), article())
    )
    assert calls[-1].url.params["id"] == "100,200"
    assert result.status == "partial" and len(result.hits) == 1
    assert any("PMID:200" in warning for warning in result.warnings)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="broken"),
        fetch_response(),
        fetch_response(article("200")),
        fetch_response(article(), article(title="different")),
        httpx.Response(
            200, text='<!DOCTYPE x [<!ENTITY x "bad">]><PubmedArticleSet>&x;</PubmedArticleSet>'
        ),
    ],
)
def test_bad_fetch(response):
    result, _, _ = execute(search_response("100"), response)
    assert result.status == "failed" and result.total_matches == 1
    assert "efetch" in result.warnings[-1]


def test_recent_and_limits():
    assert recent_query("x", date(2024, 2, 29)) == '(x) AND ("2019/02/28"[dp] : "2024/02/29"[dp])'
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: pytest.fail("unexpected request"))
    ) as client:
        for term, limit in [("", 1), ("abc", 0), ("abc", 101)]:
            with pytest.raises(ValueError):
                PubMed(client).search(term, limit)


@pytest.mark.live
@pytest.mark.skipif(os.getenv("MEDLYNX_TEST_LIVE") != "1", reason="opt in to PubMed")
def test_real_pubmed():
    with httpx.Client() as client:
        result = PubMed(client).search("36129997[uid]", limit=1)
    assert result.status == "ok", result.warnings
    record = result.hits[0].record
    assert record.pmid == "36129997" and record.publication_year == 2022
    assert record.title.startswith("Glycemia Reduction in Type 2 Diabetes")
    assert record.url == "https://pubmed.ncbi.nlm.nih.gov/36129997/"
    assert record.abstract and record.doi == "10.1056/NEJMoa2200436"
