# Medlynx evidence workflow

Start with [seven diagrams of the current implementation and its trade-offs](system.md). The following sections describe the checkpoints that led to it.

## Phase 7 local presentation

[Streamlit](../app.py) shares one Python environment with the CLI. The local single-user scope permits synchronous execution. A separate web service, database and authorization system would add state without helping this assessment.

```mermaid
flowchart LR
    A[Explicit UI action] --> B[One-use session token]
    B --> C[Workstation file lock]
    C --> D[workflow.execute]
    D --> E[(Existing SQLite checkpoints)]
    E --> F[Read-only inspection]
    G[(Delivery ledger)] --> F
    H[Reduced Phase 6 reports] --> I[Evaluation and observability]
    J[Separate interactive CLI] --> K[Validate frozen snapshot and decision]
    K --> L[Existing ledger and Gmail dispatch]
```

The [adapter](../workstation/service.py) calls the same validation and graph as the CLI. A one-use job is removed before execution. The lock prevents overlapping UI analyses, while Qdrant still owns its storage lock. A rerender reopens the selected run through the existing graph read path. The history index uses read-only SQLite and the current LangGraph saver format. Recheck that dependency when upgrading LangGraph. Session timings are not written into clinical evidence or approval snapshots.

[Report views](../workstation/results.py) display validated decisions and reviewed drafts. [Metrics views](../workstation/reports.py) load the reduced evaluation artifacts. The [demonstration](../scripts/revision_demo.py) provides a fresh corruption closure per invocation. All decisions, routing, rejection and corrective revisions still come from the application graph. The browser never submits a human reply.

## Phase 6 evaluation and observability

```mermaid
flowchart LR
    D[Frozen invented cases] -->|record only| G[Analysis graph]
    A[Original Qdrant index] --> G
    P[Live PubMed] --> G
    G --> L[Private SQLite]
    G --> M[Timing and results]
    M --> S[Offline scoring]
    D -->|labels only after execution| S
    M -->|two invented demos only| T[Fixed metadata allowlist]
    T -->|explicit publish| X[LangSmith write and readback]
```

[Evaluation](../evaluation/run.py) calls the same graph without review or delivery. Annotation fields never enter the record. Single-record workflows isolate blocks. Separate multi-study challenges measure conflict preservation, source grounding and correction. [Scoring](../evaluation/score.py) keeps proposed drafts separate from verified results. The observation log includes actual attempts and retries. Model vetoes can increase abstention even when classification accuracy is unchanged.

The shared extractor still supplies the policy facts. The [Critic](../src/medlynx/agents/critic.py) also scans raw tokens independently for selected contradictions. Two fixed alternative phrasings normalize before strict comparison. Public abstracts have a 4,096-byte input cap and 4,608-token context. Other hybrid inputs retain 2,200 bytes and 2,048 tokens. Oversized inputs fail verification. The original synthetic index still requires publication years. An undated evaluation record can reach screening without entering the index.

Context-local [timers](../src/medlynx/metrics.py) measure nodes and tool calls. The [exporter](../evaluation/traces.py) operates only after graph completion. Only the explicit publication path selects a fixed AWS US or GCP US API URL. Writes are single attempts. Readback retries only HTTP 404 and validates span identity, parentage, completion and metadata. No response from LangSmith is consumed by an agent. Raw traces, state and provider payloads remain local. The [runbook](observability.md) explains the explicit export and verification steps.

## Phase 5 human decision and effect boundary

```mermaid
flowchart TD
    V[Verified complete draft] -->|review enabled| P[Freeze snapshot and register pending review]
    V -->|review off| E[Stop]
    P --> I[LangGraph interrupt]
    I -->|Command resume| H[Check version, self address and hash]
    H -->|invalid| X[Refuse action]
    H -->|reject or exhausted| E
    H -->|content change| S[Summarizer]
    H -->|scope change| R[New retrieval and screening]
    R --> S
    S --> C[Critic]
    C -->|verified| P
    C -->|blocked or incomplete| E
    H -->|explicit approval| D[Reserve in delivery.sqlite]
    D -->|existing reservation| L[Inspect ledger]
    D -->|single claim| G[Refresh OAuth and POST once]
    G --> L
    I -. state .-> DB[(screening.sqlite)]
```

The previous graph remains the default analysis path. In a review-enabled run only a complete `verified` result enters `prepare`. [Workflow](../src/medlynx/workflow.py) freezes IDs and timestamps **before** the interrupt. LangGraph restarts the human node when resuming. Rechecking a frozen snapshot is safe to repeat. Recording a decision happens only after an explicit resume. A per-run file lock serializes local resumptions. The ledger independently enforces a single pending-to-decided transition. Full private evidence, verification history, decisions and prior versions stay checkpointed.

Two human change requests are allowed across the run. `CHANGES` toggles follow-up and study caveat counts, reuses the evidence, repeats composition and criticism and generates a new review. `SCOPE` selects the source and public search bound within the fixed research question. It clears active derived data and retrieves again. Unsupported broader clinical questions require a separate workflow. Each report retains the Phase 4 machine revision budget. A third change request terminates without sending.

[Approval](../src/medlynx/approval.py) serializes a frozen typed payload with sorted keys, compact separators, UTF-8, UTC timestamps and no NaN. SHA-256 covers the version, IDs, self address, subject, plain-text body, evidence table, limitations, provenance and a second digest of source state and review history. Raw source sentences are excluded from the message. The workflow rebuilds and checks the snapshot on resume and again before dispatch. MIME encoding uses that same immutable content. Header folding, transfer encoding and SMTP newline conventions are transport details.

[Ledger](../src/medlynx/ledger.py) commits an approval-bound reservation under `BEGIN IMMEDIATE` with unique keys on both run and approval. [Gmail](../src/medlynx/gmail.py) consumes a single-use claim before credential refresh. The HTTP call runs outside SQL transactions. A crash between the two databases can strand a decision or leave the graph behind the ledger. Check the independent ledger before considering recovery. No code automatically resumes an interrupted delivery or clears an old reservation.

## Phase 4 screening subgraph (historical baseline)

```mermaid
flowchart LR
    V[Validate] -->|valid| R[Search]
    V -->|invalid or clarify| End[Stop]
    R -->|empty or failed| End
    R -->|ok or partial| E[Screen one record]
    E -->|more| E
    E -->|complete| S[Summarize included records]
    S -->|inconsistent data| End
    S --> C[Critic]
    C -->|repairable and budget remains| S
    C -->|verified or limited result| End
    C -->|blocked or exhausted| End
    E -. hybrid .-> Q[Loopback Qwen]
    C -. hybrid .-> Q
    C -. every node persists .-> DB[(SQLite)]
```

The screening graph coordinates Search, Eligibility, Summarizer and Critic. Each report version has one source. An evidence defect or a failed verifier stops the run. Only a successfully verified, complete draft gets `terminal=verified` in analysis mode. Partial searches and zero eligible studies retain distinct outcomes.

1. Use strict evidence observations with exact source sentences or original year and publication-type fields. The rule engine groups observations by name. Conflicting values stay unresolved, while a different, definite exclusion still wins. Narrow English patterns trade coverage for inspectability. A matched sentence can still be misinterpreted.
2. In hybrid mode, [LocalReader](../src/medlynx/semantic.py) sends just the abstract as data with a task instruction and JSON schema. It checks design and enrollment against source observations during screening. During criticism a separate request identifies whether metformin is the comparison and maps event numerators to groups without seeing the proposed answer. Python checks both readings. A persistent disagreement blocks the result. The legacy Ollama path still requests complete quoted observations for candidate inclusions.
3. Generate table rows and prose directly from verified fields. Preserve quoted outcomes, results and limitations. Validate arm sizes and event counts before computing direction using exact fractions. No pooled estimate. Unsupported reporting formats can leave a result unresolved. Mixed-event direction is descriptive only.
4. Use a typed LangGraph state with JSON strings for strict nested contracts. Revalidate at node and checkpoint boundaries. SQLite sync checkpoints retain successful work after each record. Sequential processing and repeated JSON validation cost more than batching but isolate failures. Snapshot storage grows with corpus size. Read-only inspection is implemented. Automatic recovery of interrupted runs is deferred.

5. [Critic](../src/medlynx/agents/critic.py) receives the snapshot, ordered decisions and full draft. It reruns the shared extraction and policy, checks witnesses against source sentences and independently collects labeled sizes and event pairs. Direction uses cross multiplication. The verifier constructs the only allowed claim sequence from checked rows. Any extra text or missing qualification fails, including plausible paraphrases. Shared patterns and policy can produce correlated mistakes. This cannot establish arbitrary medical entailment.
6. [Review contracts](../src/medlynx/reviews.py) bind each draft to a verdict and blocking findings. The graph revalidates the verdict before routing. A malformed or unavailable Critic becomes a critical finding. Only repairable defects return to composition. Rebuild from the original eligible records, retaining checked rows for prose-only changes. Recheck every revision. A budget of 0–2 counts extra drafts, independently of model retries. The default permits at most three reviews, one retrieval and one screening pass. The graph recursion guard is separate.

## Phase 2 retrieval

```text
CLI -> agents.search.search -> one explicitly selected source
  synthetic -> validated JSON -> CPU MiniLM -> local Qdrant -> resolve IDs against JSON
  pubmed    -> ESearch JSON -> ordered PMIDs -> EFetch XML -> structured article records
Both -> typed Result -> local JSON report with run ID and duration
```

## Decisions

1. The Search Agent performs deterministic routing. The search CLI supplies the expression directly. The workflow calls the same function with a fixed scope without parsing terminal output.
2. Strict frozen Pydantic records reject type coercion and cross-source results. An identical duplicate is collapsed with a warning. A conflicting ID stops retrieval. A stable synthetic citation comes from the original JSON. Public citations use the PMID and canonical PubMed URL. A publication year can remain unknown.
3. Index one complete abstract per point using [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. Tokenizer lengths include special tokens. Refuse overflow rather than lose context. Longer corpora would need tested chunking and parent IDs. General English embeddings have no established clinical accuracy here.
4. Use normalized vectors and cosine similarity. Qdrant local stores metadata and UUIDs derived from stable record IDs. Resolve source text from the validated JSON. A digest over sorted records, schema version, model, revision, dimensions and metric selects the collection. Changed content creates a new collection. Incomplete builds are rebuilt. Old versions remain on disk. Searches check every returned ID against the corpus before slicing. Reuse assumes trusted local storage.
5. Retrieving all eight and sorting ties by ID keeps coverage auditable. This costs a full scan and sort. NumPy could suffice for eight vectors, but Qdrant provides persistence and metadata. A large corpus would need pagination for exhaustive screening and indexed top-k for exploration.
6. PubMed relevance order comes from ESearch. EFetch results are joined by PMID even if XML order differs. Nested inline text is retained and structured abstract labels are joined with newlines. This is a plain-text rendering, not raw XML. Prefer journal publication date, then article date, preserving source and precision. Unavailable abstracts stay null. Unreturned IDs cause a partial or failed result. Non-article records are not parsed.
7. Only transient PubMed reads retry. Each endpoint has three total attempts with exponential waits and jitter, 5 s connect and 20 s per other HTTP timeout, and 0.4 s minimum between starts per client. Numeric Retry-After values up to 30 s are honored. Longer or nonnumeric values defer the request. No global rate limiter or wall-clock deadline. Authentication and malformed responses fail closed.
