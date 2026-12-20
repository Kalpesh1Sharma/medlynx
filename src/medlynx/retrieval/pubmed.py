"""Bounded PubMed searches. This adapter never receives local dataset records."""

import os
import random
import re
import time
from datetime import date
from xml.etree.ElementTree import ParseError

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from medlynx.models import Hit, Record, Result

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TRANSIENT = {408, 429, 500, 502, 503, 504}


def recent_query(term: str, today: date) -> str:
    try:
        start = today.replace(year=today.year - 5)
    except ValueError:  # Leap day
        start = today.replace(year=today.year - 5, day=28)
    return f'({term}) AND ("{start:%Y/%m/%d}"[dp] : "{today:%Y/%m/%d}"[dp])'


def _text(element):
    return "".join(element.itertext()).strip() if element is not None else ""


def _publication(article):
    for path in ("Journal/JournalIssue/PubDate", "ArticleDate"):
        node = article.find(path)
        if node is None:
            continue
        label = node.findtext("MedlineDate") or " ".join(
            value for tag in ("Year", "Month", "Day", "Season") if (value := node.findtext(tag))
        )
        if label:
            year = re.match(r"^(\d{4})\b", label)
            return label, int(year[1]) if year else None, path
    return None, None, None


def parse_article(item) -> Record:
    pmid = item.findtext("MedlineCitation/PMID", "").strip()
    article = item.find("MedlineCitation/Article")
    if article is None:
        raise ValueError("Missing article")
    label, year, source = _publication(article)
    sections = []
    for section in article.findall("Abstract/AbstractText"):
        text = _text(section)
        if text:
            sections.append(f"{section.get('Label')}: {text}" if section.get("Label") else text)
    return Record(
        source_type="pubmed",
        record_id=f"PMID:{pmid}",
        pmid=pmid,
        title=_text(article.find("ArticleTitle")),
        publication_year=year,
        publication_date=label,
        date_source=source,
        publication_types=tuple(
            _text(t) for t in article.findall("PublicationTypeList/PublicationType")
        ),
        abstract="\n".join(sections) or None,
        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        doi=item.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']"),
    )


class RequestFailure(Exception):
    """Safe failure detail with no request URL, secrets or response content."""


class PubMed:
    def __init__(self, client: httpx.Client, sleep=time.sleep):
        self.client = client
        self.sleep = sleep
        self.retries = 0
        self.last_request = None

    def _get(self, endpoint, **params):
        params.update(db="pubmed", tool="medlynx")
        for key in ("email", "api_key"):
            if value := os.getenv("NCBI_" + key.upper()):
                params[key] = value
        for attempt in range(3):
            if self.last_request is not None:
                self.sleep(max(0, 0.4 - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            wait = 2**attempt + random.uniform(0, 0.25)
            try:
                response = self.client.get(
                    BASE + endpoint + ".fcgi", params=params, timeout=httpx.Timeout(20, connect=5)
                )
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as exc:
                reason = type(exc).__name__
            except httpx.HTTPError as exc:
                raise RequestFailure(type(exc).__name__) from None
            else:
                if response.status_code == 200:
                    return response
                reason = f"HTTP {response.status_code}"
                if response.status_code not in TRANSIENT:
                    raise RequestFailure(reason)
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    if not retry_after.isdecimal() or int(retry_after) > 30:
                        raise RequestFailure(reason + "; retry deferred")
                    wait = max(wait, int(retry_after))
            if attempt == 2:
                raise RequestFailure(reason + "; attempts exhausted")
            self.retries += 1
            self.sleep(wait)

    def search(self, query: str, limit: int = 20) -> Result:
        if not query.strip() or len(query) > 1500 or not 1 <= limit <= 100:
            raise ValueError("PubMed needs a query of 1–1500 characters and limit of 1–100")
        self.retries = 0
        warnings = []
        total = translated = None
        stage = "esearch"

        def result(status, hits=()):
            return Result(
                source="pubmed",
                query=query,
                status=status,
                hits=hits,
                limit=limit,
                total_matches=total,
                order="PubMed relevance",
                retries=self.retries,
                translated_query=translated,
                warnings=tuple(warnings),
            )

        try:
            data = self._get(
                stage, term=query, retmode="json", retmax=limit, sort="relevance"
            ).json()["esearchresult"]
            if data.get("errorlist") or data.get("ERROR"):
                raise RequestFailure("PubMed reported a query error")
            count = data["count"]
            translation = data.get("querytranslation")
            if not re.fullmatch("[0-9]+", str(count)) or not isinstance(data["idlist"], list):
                raise ValueError
            if translation is not None and not isinstance(translation, str):
                raise ValueError
            total, translated = int(count), translation
            ids = list(dict.fromkeys(data["idlist"]))
            if any(not re.fullmatch("[0-9]+", x) for x in ids) or len(ids) > min(total, limit):
                raise ValueError
            if data.get("warninglist"):
                warnings.append("ESearch returned warnings. Inspect the translated query.")
            if total == 0:
                return result("empty")
            if not ids:
                raise ValueError
            if len(ids) != len(data["idlist"]):
                warnings.append("Duplicate ESearch IDs collapsed")
            incomplete = len(ids) < min(total, limit)
            if incomplete:
                warnings.append("Fewer unique search IDs than expected")
            stage = "efetch"
            root = ElementTree.fromstring(self._get(stage, id=",".join(ids), retmode="xml").content)
            if root.tag != "PubmedArticleSet" or root.find(".//ERROR") is not None:
                raise ValueError
            records = {}
            for item in root.findall("PubmedArticle"):
                try:
                    record = parse_article(item)
                except ValueError:
                    incomplete = True
                    warnings.append("Invalid article omitted")
                    continue
                if record.pmid not in ids:
                    raise RequestFailure("Unexpected PMID")
                if record.pmid in records:
                    if records[record.pmid] != record:
                        raise RequestFailure("Conflicting PMID records")
                    warnings.append("Duplicate EFetch record collapsed")
                records[record.pmid] = record
            hits = []
            for rank, key in enumerate(ids, 1):
                if key not in records:
                    warnings.append(f"Missing EFetch record: PMID:{key}")
                    incomplete = True
                    continue
                record = records[key]
                if not record.abstract:
                    warnings.append(f"No abstract: PMID:{key}")
                if not record.publication_year:
                    warnings.append(f"No clear publication year: PMID:{key}")
                hits.append(Hit(record=record, rank=rank))
            if not hits:
                raise RequestFailure("No usable records for returned IDs")
            return result("partial" if incomplete else "ok", tuple(hits))
        except RequestFailure as exc:
            warnings.append(f"{stage}: {exc}")
        except (ValueError, TypeError, KeyError, AttributeError, ParseError, DefusedXmlException):
            warnings.append(f"{stage}: invalid provider response")
        return result("failed")
