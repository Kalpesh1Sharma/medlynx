# Medlynx · Clinical Evidence Intelligence

**Retrieve. Examine. Verify. Review.**

Medlynx screens abstracts for trials of metformin and cardiovascular outcomes in adults with type 2 diabetes. It preserves the evidence behind each decision, checks the cited report and requires a human decision before a self-addressed Gmail attempt. This is a private engineering assessment. The supplied studies are fictional. The prototype is not clinically validated and provides no medical advice.

**Reviewer route** · [Three answers](docs/answers.md) · [Assessment matrix](docs/acceptance-matrix.md) · [Architecture](docs/system.md) · [Failure investigation](docs/walkthrough.md#the-failure-to-defend) · [Final audit](docs/phase-8.md)

## Run from the repository root

Verified on Windows with PowerShell, Git, uv 0.13.14 and Python 3.12.16. A CPU suffices for the rules workflow with MiniLM. First installation requires internet for Python, dependencies and about 92 MB of pinned embedding files unless cached. Allow disk space for CPU Torch, the environment and local checkpoints.

**Reviewer setup.** The private repository and review ZIP both omit the two original assessment files. Obtain unchanged copies separately from the assessment owner. Create a local `requirements/` directory at the repository root and place the files there with these exact names.

| Required local path | Used for |
| --- | --- |
| `requirements/synthetic_clinical_abstracts.json` | Synthetic indexing, screening and tests |
| `requirements/Multi Agent Assigment.pdf` | Assessment file integrity tests |

Keep these files local. Do not commit or redistribute them. A Git clone is already initialized. Only if you extracted a ZIP without Git metadata, run `git init -q` in the extracted directory for the ignore-rule tests. No remote is needed.

```powershell
uv python install 3.12.16 --no-bin
uv sync --frozen --python 3.12.16
uv run --frozen medlynx model
uv run --frozen medlynx index
uv run --frozen streamlit run app.py
```

Open [127.0.0.1:8501](http://127.0.0.1:8501). Select **Research → Run analysis** with Rules only and review unchecked. Filter **Needs Review**, inspect SYN003, then compare **Evidence** with **Critic**. Run **Critic demo** for a controlled error and real repair. **Evaluation** and **Observability** read saved reports without credentials. Stop with Ctrl+C. Avoid simultaneous CLI and UI access to the same Qdrant index.

## CLI examples

```powershell
$q = 'Which synthetic studies qualify under the screening rules?'
$r = uv run --frozen medlynx run --source synthetic --question $q | ConvertFrom-Json
$r.terminal
$r.decisions | Select-Object record_id, verdict, failed, missing, conflicts
$r.draft.rows | Select-Object citation, total, comparator, counts, duration
$r.draft.synthesis
uv run --frozen medlynx show --run-id $r.run_id
uv run --frozen python scripts/revision_demo.py
```

**Live search** needs NCBI network access. The graph sends a fixed public query over the five years through the UTC search date. The limit defaults to 20 and accepts 1–100. Free text stays local. Use public terms only with the separate retrieval-only `medlynx search` command.

```powershell
uv run --frozen medlynx run --source pubmed --pubmed-limit 5 --question "Which recent PubMed trials investigate metformin and cardiovascular outcomes in adults with type 2 diabetes?"
```

**Hybrid** requires a trusted local Ollama service on 127.0.0.1:11434 with [the pinned Qwen digest](docs/security-and-privacy.md). The model is about 1.93 GB plus runtime memory. If missing, obtain the model separately with `ollama pull qwen2.5:3b`. A different digest may be served for a mutable tag. Check identity before use. No hosted fallback.

```powershell
ollama list
uv run --frozen medlynx run --source synthetic --mode hybrid --question $q
```

## Architecture and policy

```mermaid
flowchart LR
    U[CLI or Streamlit] --> G[LangGraph]
    G --> S[Search]
    S --> E[Eligibility]
    E --> A[Summarizer]
    A --> C[Critic]
    C -->|repairable, at most twice| A
    C -->|complete and review requested| H[Freeze and pause]
    H -->|explicit CLI approval| L[Reserve in SQLite]
    L --> M[Gmail attempt]
    G --> D[(SQLite checkpoints)]
```

| Responsibility | Implementation and rationale |
| --- | --- |
| Search | Pinned MiniLM and persistent local Qdrant rank whole fictional abstracts. Screening uses all eight. PubMed ESearch and EFetch retain real titles, dates, URLs and PMIDs in a separate run. |
| Eligibility | Python matches source passages and applies fixed criteria. Require a human randomized trial from 2015 onward, reported enrollment greater than 50, adult type 2 diabetes, metformin comparison and cardiovascular outcome. A definite exclusion wins. Unresolved required evidence otherwise gets Needs Review. |
| Summarizer | Python templates use only included rows. They preserve arm counts and limitations, report mixed directions and avoid pooling or causal claims. |
| Critic | Rechecks citations, arithmetic, witnesses, omissions and wording. Two revisions at most. Unresolved problems block review. Shared recognition can cause correlated errors. |
| Coordination | LangGraph makes conditional routes and human interruption explicit. Pydantic validates structure. SQLite stores checkpoints and a separate delivery ledger. |

Rules mode makes no generative calls. Hybrid asks local Qwen to read design and enrollment, then comparison and event counts. Disagreement can prevent verification. Python owns policy, synthesis, routing and authorization. See [prompts](src/medlynx/semantic.py) and the [legacy extraction adapter](src/medlynx/provider.py).

Read `terminal` before using any draft. Empty search, partial retrieval, no eligible studies and failure are distinct. A verified report passed configured checks. It has no implicit approval. Exit 2 indicates unresolved input or partial results. Exit 1 includes processing failures, blocked or exhausted verification and uncertain delivery.

## Record the completed delivery

**The genuine self-delivery and receipt reconciliation are complete. Do not send again.** [Reduced evidence](artifacts/evaluation/phase6-delivery.json) and the [final audit](artifacts/evaluation/phase8-audit.json) distinguish application approval, reservation, Gmail acceptance and candidate-confirmed receipt. No automated inbox access.

For a separately authorized workflow, [desktop setup](docs/gmail.md) uses only `gmail.send`. The `--review` option freezes a verified report. Only the interactive `medlynx review` CLI can approve, reject or request changes. Approval immediately attempts delivery. A changed payload requires fresh review. A unique reservation prevents automatic repeat attempts. Inspect unknown outcomes manually.

## Reproduce the evaluation

| Recorded held-out result | Rules | Hybrid |
| --- | ---: | ---: |
| Correct classifications | 20/22 | 20/22 |
| Macro F1 | 0.9084 | 0.9084 |
| Include precision / recall | 100% / 83.33% | 100% / 83.33% |
| Matched fields | 174/176 | 174/176 |
| Verified / no eligible / blocked | 5 / 17 / 0 | 4 / 13 / 5 |
| Elapsed across 22 cases | 0.91 s | 25.26 s |

Both modes matched 8/8 original labels. Held-out errors involved mixed ages and lottery assignment. The candidate [reviewed 11 selected cases with AI assistance](docs/evaluation.md#annotation-limitations). The small, AI-authored reference set lacks clinical expert validation. Development testing exposed three false inclusions accepted by both Eligibility and Critic. An extra contrary-evidence check helped detect 16/16 targeted faults, up from 13/16. [Evaluation](docs/evaluation.md) · [Scenario table](docs/reliability.md) · [Private LangSmith evidence](docs/observability.md)

```powershell
uv run --frozen python -m evaluation benchmark --split heldout --mode rules
uv run --frozen python -m evaluation critic
uv run --frozen pytest -q --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv lock --check
uv pip check
```

For the opt-in run set `$env:MEDLYNX_TEST_MODEL="1"` and `$env:MEDLYNX_TEST_LIVE="1"`, repeat pytest with a fresh base directory, then remove those variables. The two opt-ins use CPU MiniLM and public PubMed. Gmail and LangSmith fault tests use doubles. [Frozen benchmark protocol](evaluation/README.md) · [Reproduction record](docs/phase-8.md)

## Privacy and limitations

Keep the project private and loopback-only. Store secrets outside tracked files. [Configuration example](.env.example) lists optional process variables with no dotenv loading. Keep `.medlynx/`, console output, local downloads and screenshots private. Retrieved text is untrusted. Automatic tracing stays disabled. The two existing metadata-only LangSmith demonstrations require no repeat upload.

This is a single-user English-language screening prototype. A fixed query can miss trials. Abstracts can omit decision-critical facts. Local storage is trusted, and recovery is manual. See [security controls](docs/security-and-privacy.md), [AI assistance disclosure](docs/ai-assistance.md) and [the eight-minute walkthrough](docs/walkthrough.md). Codex contributed implementation, tests, evaluation fixtures and documentation. Candidate actions are identified separately.
