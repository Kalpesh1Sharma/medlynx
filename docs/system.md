# System design and final engineering audit

Each diagram depicts a different boundary in the code. [Historical decisions](architecture.md) and [the acceptance matrix](acceptance-matrix.md) give supporting evidence.

## 1. System

```mermaid
flowchart LR
    UI[Local Streamlit] --> W[workstation.service]
    CLI[CLI] --> X[workflow.execute]
    W --> X
    X --> G[LangGraph]
    G --> S[Search]
    G --> E[Eligibility]
    G --> A[Summarizer]
    G --> C[Critic]
    E -. hybrid .-> Q[Loopback Ollama and Qwen]
    C -. hybrid .-> Q
    G --> DB[(Checkpoint SQLite)]
    CLI -->|interactive decision| X
    G -->|approved version only| L[(Delivery SQLite)]
    L -->|claimed attempt| M[Gmail API]
    EV[Evaluation runner] --> X
    EV --> R[Reduced reports]
    EV -->|explicit demo publish only| LS[LangSmith]
    R --> UI
```

[CLI](../src/medlynx/cli.py) and [workstation](../workstation/service.py) call the same graph. The CLI also provides retrieval-only and ledger commands. The coordinator is code. Generative interpretation occurs only in optional local model calls. No agent can call a mail tool from a study or prompt.

## 2. State transitions

```mermaid
flowchart TD
    V[Validate] -->|valid| R[Retrieve]
    V -->|invalid, clarify, unsupported| End[Stop]
    R -->|ok or partial| E[Screen one record]
    R -->|empty or failed| End
    E -->|next hit| E
    E -->|finished| S[Summarize eligible rows]
    S -->|inconsistent draft| End
    S --> C[Critic]
    C -->|repairable within budget| S
    C -->|analysis only, incomplete, no eligible, blocked or exhausted| End
    C -->|verified and review enabled| P[Freeze and register]
    P --> H[Interrupt for human]
    H -->|reject or exhausted change budget| End
    H -->|detail change| S
    H -->|scope change| R
    H -->|approved| D[Dispatch once]
    D --> End
```

See [build_graph and execute](../src/medlynx/workflow.py). Input validation precedes search. A received partial set can be screened, but only terminal `verified` reaches preparation. A clean round on a no-eligible draft is still `no_eligible`. No response leaves an interrupt pending. Machine and human changes each have their own two-change limit. A content change toggles detailed rendering and triggers recomposition and verification. Scope changes clear old evidence. The recursion limit of 350 is an additional stop.

## 3. Retrieval and screening

```mermaid
flowchart LR
    S{Chosen source} -->|synthetic| M[Hash-verified MiniLM]
    M --> V[(Local Qdrant cosine index)]
    V --> J[Join every ranked ID to original text]
    S -->|PubMed| P[Fixed five-year ESearch]
    P -->|returned IDs| F[EFetch and parse XML]
    J --> R[Typed single-source Result]
    F --> R
    R --> W[Explicit witnesses]
    W --> T[Thresholds and exclusions]
    T -->|optional model cross-check| Q[Design and total reading]
    Q --> D[Finalize decision]
    T -->|rules| D
    D -->|Include only| A[Cited rows and bounded prose]
```

[MiniLM](../src/medlynx/retrieval/embeddings.py) encodes each complete abstract locally. [Qdrant](../src/medlynx/retrieval/synthetic.py) indexes normalized 384-dimensional vectors and metadata. A content-derived collection version, UUID checks and coverage checks link back to local text. Ties break by record ID. The workflow always uses the approved fixed scope. The separate CLI search can return top-k. Ranking all eight avoids losing exclusions or ambiguous records. [PubMed](../src/medlynx/retrieval/pubmed.py) retains ID order and validates response identities, query, dates and warnings. No crossing the source boundary.

## 4. Critic and repair

```mermaid
flowchart LR
    D[Draft plus evidence and decisions] --> C[Recompute policy and inspect contrary passages]
    C --> N[Check metadata, quotations, labeled counts and attribution]
    N --> B[Check allowed claims and qualifications]
    B -->|hybrid and no prior finding| Q[Blind comparison reading]
    B -->|otherwise| J{Review}
    Q --> J
    J -->|clean| T[Resolve terminal from upstream status]
    J -->|repairable and budget remains| R[Rebuild from evidence]
    R --> D
    J -->|unsafe or exhausted| X[Withhold approval]
```

[Critic](../src/medlynx/agents/critic.py) verifies constrained prose and recomputes directions by integer cross-products. It can reuse rows only for prose-only repairs. Conflicting or unsupported evidence, identity errors or unavailable verification can block a report. [LocalReader](../src/medlynx/semantic.py) prompts for design and enrollment during screening, and comparison role and numerators during review without passing the proposed answer. Qwen can veto unsupported readings. It cannot introduce a study or override a failed rule. The older CLI-only `ollama` mode checks proposals for baseline inclusions via [provider](../src/medlynx/provider.py). It is a distinct experimental mode. Pure rules runs, table assembly and synthesis are deterministic.

## 5. Approval and Gmail

```mermaid
sequenceDiagram
    participant G as Graph
    participant H as Human via CLI
    participant L as Ledger
    participant API as Gmail
    G->>L: Register immutable snapshot identity
    G-->>H: Pause and display exact payload
    H->>G: Explicit decision for version and digest
    G->>G: Rebuild and compare recipient, snapshot and evidence
    G->>L: Consume pending decision once
    alt Approved latest version
        G->>L: Commit unique delivery reservation
        G->>L: Claim unused Gmail attempt
        G->>G: Check self and refresh OAuth
        G->>API: One POST if preflight succeeds
        API-->>G: Response or uncertain outcome
        G->>L: Record accepted, failed or unknown
    else Rejected or changed
        G-->>H: Stop or reverify, no send
    end
```

[Snapshot](../src/medlynx/approval.py) binds the exact plain-text message, recipient and evidence by SHA-256. This is an integrity check in a trusted environment. There is no cryptographic user signature. The configured self address and token binding do not independently prove ownership of the Google account. The candidate selects the matching account. [Gmail](../src/medlynx/gmail.py) sends a MIME representation, with no automatic resend or second recipient.

## 6. Persistence and uncertainty

```mermaid
flowchart TD
    T[Run UUID] --> S[(screening.sqlite)]
    S --> C[Timeline, rounds, interrupt and frozen payload]
    C -->|read only| U[show or workstation]
    T --> L[(delivery.sqlite)]
    L --> A[Review identity, version and decision]
    A --> R[Reservation and started timestamp]
    R --> O[Provider status]
    O --> P[Separate personal receipt observation]
    R -->|process loss| X[Manual inspection, no automatic replay]
```

[Ledger](../src/medlynx/ledger.py) commits before network I/O. No transaction can atomically commit a local row and Gmail acceptance. A process dying after the reservation can lose delivery or leave it uncertain. Checkpoint data can predate reconciliation. A per-thread lock serializes resumes. SQLite uniqueness and conditional updates protect a single intact local journal. A different run, restored backup, external sender or deleted journal is outside that guarantee.

## 7. Observability

```mermaid
flowchart LR
    M[Context-local timings] --> V{Explicit two-demo export}
    V -->|off| P[Local preview]
    V -->|on| B[Rebuild metadata only]
    B --> A[Check origin and workspace]
    A --> W[One POST per span]
    W --> Q[Resolve project via v2 sessions]
    Q --> R[GET v2 run by ID]
    R -->|404 and budget remains| R
    R --> C[Compare project, ancestors and metadata]
    C --> F[Separate confirmation report]
```

[Exporter](../evaluation/traces.py) sends neither automatic graph traces nor original corpus content. Agent timings overlap nested tools. A failed export does not change screening or re-enter the graph. An explicit command rerun would create new IDs.

## Why these tools

| Choice | Benefit here | Cost or credible alternative |
| --- | --- | --- |
| Python and Pydantic | Same typed contracts across CLI, tests and UI | Schemas validate form, not truth. Plain dataclasses would need explicit nested validation |
| LangGraph | Durable interrupts, visible routes and bounded loops | More setup than a function pipeline. A small explicit state machine would suffice for analysis alone |
| MiniLM and Qdrant | Offline semantic search, reusable vectors and metadata | A scan is simpler for eight studies. FAISS needs separate metadata management |
| PubMed E-utilities | Direct IDs, abstracts and bounded requests | Search syntax and relevance drift require logging and review. A connector would add another dependency |
| Local Qwen and Ollama | Inspectable structured disagreements without hosted study uploads | Higher latency, model and hardware constraints. Pure rules performed equally on measured classification |
| SQLite and file locks | Transactional local constraints with no service | Trusted single-machine operations. A shared server database and durable jobs would be needed across hosts |
| Gmail API and direct HTTPX dispatch | Explicit scope and visible attempt boundary | Requires consent and manual reconciliation. Generic auto-retrying clients can duplicate requests |
| LangSmith REST | Precise metadata selection and readback | API maintenance, retention and regional configuration. SDK automation risks collecting full state |
| Streamlit | Local Python-native demonstrator | Reruns require explicit one-use submissions. A separate frontend adds state and security surface |

## Maintenance findings

Two similarly worded evidence checks in Summarizer and Critic are intentional cross-checks but can share blind spots. The plural causality caveat is one such example. Current tests force omission of that passage. Reducing all checks to one helper would weaken the independent test. The shared eligibility recognizer remains the larger correlated risk. Prompt constants and the legacy adapter still have callers and regression tests. There is no second agent implementation in the browser. The workstation's latest-checkpoint query depends on the locked LangGraph SQLite format. Retest it before upgrades. No broad framework change is justified by this audit.
