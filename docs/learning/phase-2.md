# Phase 2 learning note · How Medlynx finds evidence

Start with a prediction. For a question about cardiovascular outcomes in adults taking metformin, which record comes first? Open the [saved ranking](../../artifacts/evaluation/synthetic.json). SYN007 comes first, even though its text describes an observational study. A search engine finds related material. A screening engine must still decide what qualifies.

## 1. Environment and model integrity

**Beginner.** A lockfile is a shopping list with exact versions. The embedding model is an additional download. Two people can install the same Python packages and still load different models.

**Engineering.** Read pyproject.toml, uv.lock and [embeddings.prepare_model](../../src/medlynx/retrieval/embeddings.py). uv locks the package graph including CPU Torch. The model manifest pins ten files to one revision and verifies SHA-256 before use. Only the model command requests missing files. An automatic latest-model download would be simpler but could silently change rankings. Hashes depend on trusting the original manifest. Checking weights and importing Torch also add startup cost.

**Interview.** Why does a successful uv sync leave another setup step? Model weights are independent of the Python package versions.

**Exercise.** Run the model command twice. Locate the early continue that avoids another download. Explain why matching hashes do not establish model accuracy.

## 2. Source contracts and routing

**Beginner.** Each result has a label that explains where it came from. The search choice determines whether Medlynx contacts PubMed or reads the local corpus.

**Engineering.** Follow [cli.main](../../src/medlynx/cli.py) into [agents.search.search](../../src/medlynx/agents/search.py) and [models.Record, Hit and Result](../../src/medlynx/models.py). A Record is evidence, a Hit adds query-specific rank, and a Result adds search context. Frozen models with tuples discourage accidental edits. Model validators reject mixed sources and conflicting identity fields. Local records require text and a null PMID. Public records may lack text. Plain dictionaries would reduce initial code but push these checks into each consumer. Our separate routes also keep Torch out of live-only startup. No model interprets the question yet.

**Interview.** Does a valid schema prove a title is accurate? It guarantees only the constraints we validate. Factual checks still require a source.

**Exercise.** Find test_source_isolation and predict what happens when a synthetic hit is placed in a PubMed result. Explain why a missing abstract and an empty search differ.

## 3. Tokens and embeddings

**Beginner.** The tokenizer breaks text into pieces. The encoder converts the sequence into a list of 384 numbers representing meaning. A token can be part of a word. The vector length stays fixed even when two abstracts have different lengths.

**Engineering.** In Encoder.lengths, the actual tokenizer counts special tokens without truncation or padding. The observed maximum is 111. Encoder.encode checks the 256-token limit, runs Sentence Transformers on the CPU, requests normalized vectors and validates the output shape. A matrix of eight 384-dimensional float32 vectors occupies about 12 KiB before storage overhead. The model costs considerably more memory. One complete abstract per vector preserves context. Sentence chunks could improve localized matches in longer documents but would need parent identifiers and deduplication.

**Interview.** Why reject a 300-token abstract? A truncated ending could hide a key qualification. The current implementation fails visibly until deliberate chunking is available.

**Exercise.** Run the index command and compare SYN001 and SYN006. Predict their embedding dimensions and explain why different token counts yield the same shape.

## 4. Qdrant, cosine ranking and exhaustive coverage

**Beginner.** Imagine each vector as an arrow. Two arrows pointing in similar directions receive a higher cosine score. A score of 0.85 does not mean 85% probability of eligibility.

**Engineering.** In [synthetic.py](../../src/medlynx/retrieval/synthetic.py), load_records rejects conflicting duplicates. SyntheticIndex._ensure writes UUID-addressed points with metadata. The collection digest includes the sorted records and encoding configuration. A title correction selects a new collection even if abstract text stayed identical. This intentionally favors correctness over incremental update complexity. On normalized vectors cosine equals the dot product. SyntheticIndex.search checks the entire set of returned identifiers, sorts descending with a stable ID tie-break, then applies the optional limit. The full scan is cheap here. For millions of vectors, separate approximate exploration from exhaustive paginated screening.

**Interview.** Why keep a citation ID when Qdrant already has a UUID? The UUID addresses a storage point. The original record ID lets a reviewer verify the source independently.

**Exercise.** Compare the first hit for “experimental cardiac injury in rodents” and “retrospective data from patients prescribed treatment in routine practice”. Repeat the broad README query with a limit of three. Find the position of SYN008 when the limit is removed. Explain the recall risk.

## 5. PubMed and provenance

**Beginner.** ESearch gives a list of catalogue numbers. EFetch uses those numbers to retrieve the articles' metadata and available abstracts. A list can have 51 entries even when we request only three records.

**Engineering.** Read [PubMed.search, parse_article and recent_query](../../src/medlynx/retrieval/pubmed.py). The query includes a rolling date filter when requested. ESearch JSON provides count, IDs and translated terms. EFetch XML is parsed using defusedxml. The adapter joins articles by PMID, restores search order and preserves inline text and partial date precision. Rejoining by array position would silently misattribute reordered results. Screen scraping would couple retrieval to page layout. Field filters can still exclude unindexed research. A matched drug may be background treatment.

**Interview.** Why did two identical searches have different top-three lists? The provider returned different relevance orders. We recorded the observed outputs without assuming a cause. A fixed PMID test makes the metadata check repeatable.

**Exercise.** Compare the PubMed artifact's total_matches, limit and number of hits. Follow one URL and check title, publication date and DOI. Point out which parts of the live query could narrow recall.

## 6. Failure handling and proof

**Beginner.** “The library found no matches” and “the library could not answer” require different responses. A third possibility is that only some requested records arrived.

**Engineering.** PubMed._get uses timeouts, pacing and at most three attempts per endpoint. Backoff increases the wait and jitter helps avoid synchronized retries. Invalid requests stop immediately. PubMed.search returns empty only after a valid zero-count response. Missing fetch IDs produce partial if any usable hits remain. With none usable, retrieval fails. [MockTransport tests](../../tests/test_pubmed.py) exercise the real parser and retry logic with controlled responses. They cannot prove connectivity. The live test makes a real fixed-ID request. The [local model test](../../tests/test_synthetic.py) rebuilds and reopens a real persistent store. Blindly retrying a future Gmail send could duplicate an external action.

**Interview.** Why not use only live tests? A live service cannot reliably produce a timeout at a chosen step. Controlled errors make recovery paths reproducible.

**Exercise.** Read test_retry_exhaustion. Predict calls, retries and final status for three 503 responses. Then trace a successful ESearch followed by an incomplete EFetch. Explain what the evidence consumer must disclose.

## Teach-back

Draw both retrieval routes from memory. Explain what stays local, why a high score cannot authorize inclusion, how an index becomes stale and why a failed request cannot establish absence of evidence. Then use the saved run IDs to demonstrate both paths.

Covered here are retrieval, provenance and failure handling. Your independent explanation still needs rehearsal. Prompt design, screening, synthesis, Critic review, approval, Gmail and trace interpretation belong to later phases.
