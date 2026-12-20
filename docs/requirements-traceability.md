# Medlynx requirements and roadmap

IDs correspond to the Phase 1 matrix. The Brainbox PDF and supplied dataset remain authoritative.

## Phase 8 final disposition

Use the [final requirement matrix](acceptance-matrix.md) for mandatory versus optional status, test evidence and demonstration procedures. The earlier tables are historical. Candidate recording and submission authorization remain outstanding.

## Phase 7 presentation and review

The Streamlit workstation is optional under the original assessment. The mandatory CLI and backend evidence below remain applicable. [Phase 7 report](phase-7.md) records the real runs and limits.

| Capability | Implementation and evidence | Boundary |
| --- | --- | --- |
| Retrieval, eligibility, synthesis and verification | [Service](../workstation/service.py), [report views](../workstation/results.py), real rules and hybrid browser runs | A selected source and the existing policy only |
| Revision and rejection | [Shared fault fixture](../scripts/revision_demo.py), [AppTest coverage](../tests/test_workstation.py) | Controlled corruption, real Critic |
| Human review and delivery history | Immutable payload preview, live ledger inspection, stale review and delivery doubles | Decisions and dispatch remain CLI-only |
| Evaluation and traces | [Artifact views](../workstation/reports.py), confirmed AWS evidence | No UI export to LangSmith |
| Local access, repeat actions and history | [Loopback configuration](../.streamlit/config.toml), submission token, file lock and checkpoint tests | Single user, manual recovery |
| Walkthrough and disclosure | [Learning guide](learning/phase-7.md), [AI disclosure](ai-assistance.md) | Candidate demonstration pending |

## Phase 6 acceptance matrix

Source of record is the private two-page assessment PDF and the supplied eight-record JSON. The rows below summarize the requirements in assessment order. Complete applies to the demonstrated scope. The historical matrices below retain the earlier checkpoints.

**Phase 6 accepted.** Both LangSmith traces have authenticated evidence. The candidate's own 5–10 minute presentation remains outstanding. The local repository has not been published or delivered. The earlier Gmail demonstration is genuine. A personal receipt observation and its separate ledger timestamp must not be conflated.

### Mandatory assessment requirements

| Requirement | Implementation | Verification method and evidence | Limitation | Status |
| --- | --- | --- | --- | --- |
| Accept a research question and select an evidence source | cli.py, workflow.validate | test_validate_before_search, [three cited answers](evaluation.md) | Fixed demonstration question family, separate runs | Complete |
| Search the live public literature | agents/search.py, retrieval/pubmed.py | [Five real fetched articles](../artifacts/evaluation/phase6-pubmed.json) and separate PMID verification | Bounded relevance window | Complete |
| RAG over supplied abstracts with metadata and citations | retrieval/embeddings.py, retrieval/synthetic.py | Real MiniLM/Qdrant persistence test, [original graph](../artifacts/evaluation/phase6-original.json) | Full scan of small local corpus | Complete |
| Retain text, identifiers and URLs and separate real and fictional sources | models.Record, Result, workflow.fetch | test_source_isolation, test_reject_mixed_retrieval and tested readback | Full text stays local, synthetic records use IDs only | Complete |
| Four agents coordinated with explicit routing, prompts and stopping conditions | agents directory, workflow.build_graph, semantic.INSTRUCTIONS, provider.INSTRUCTIONS | [Architecture](architecture.md) and [measured local spans](../artifacts/evaluation/phase6-local-traces.json) | Model readings are optional, synthesis uses templates | Complete |
| Include human randomized trials matching age, diabetes, treatment and cardiovascular outcomes | agents/extraction.py, screening.decide | Supplied 8/8, [held-out comparison](evaluation.md) | Lottery and mixed-age failures on novel wording | Complete |
| Enforce year ≥2015 and reported total >50 | screening.RULES and decide | test_boundaries, independent 49/50/51 and undated cases | No inference by adding arms | Complete |
| Explicit exclusion reasons and missing-detail review, with witnesses | screening.Decision, Observation | test_conflict_and_precedence and [field scores](evaluation.md) | Recognizer may omit supporting facts | Complete |
| Included-only cited evidence table, design, participants, interventions, outcomes and limitations | agents/summarizer.py | test_assessment_oracle_and_cited_draft, test_reject_excluded_and_wrong_source | Abstract-only support | Complete |
| Plain language summary, conflicts retained, no invented statistics or medical advice | summarize, agents/critic.py | [Six fractions](../artifacts/evaluation/phase6-original.json), test_prose_defects | Limited syntax | Complete |
| Critic checks weak claims and contradictions, requests bounded repair | agents/critic.py, reviews.py, workflow.critique | [16/16 development faults](../artifacts/evaluation/phase6-critic-after.json), exhaustion and invalid output tests | Shared policy and helpers | Complete |
| Pause after verification and display exact recipient, subject, report and evidence | workflow.prepare and human, cli.prompt_review | [Candidate checkpoint](phase-5.md), test_prompt_exact_confirmation | Explicit review mode is required | Complete |
| Approve, reject or change and reverify | approval.Reply, graph resume | [Restart experiment](../artifacts/evaluation/phase5-interrupt.json), test_human_changes_recheck_budget_and_scope | Controlled details and scope | Complete |
| Exact version and recipient binding, no implicit approval | approval.Snapshot and checked | test_mutations_after_approval, test_changed_self_address, test_no_implicit_decision | Trusted single user | Complete |
| Self-delivery with desktop OAuth, gmail.send only, private secrets | gmail.py, .gitignore | [One accepted real message](../artifacts/evaluation/phase6-delivery.json), personal receipt, test_desktop_consent_only_send | Send-only permissions preclude inbox verification | Complete |
| Persist decisions, provider state and uncertain outcomes without blind retry | ledger.py, workflow.dispatch | Concurrent dispatch, crash and transport tests in [reliability](reliability.md) | At most one attempt per intact local run | Complete |
| Sample question 1, mixed fictional results | agents/summarizer.py | [Cited synthetic answer](evaluation.md) checked against all fractions | No pooling or significance claim | Complete |
| Sample question 2, all eight decisions and reasons | agents/eligibility.py | [Classification table](evaluation.md), supplied-record oracle | Fictional only | Complete |
| Sample question 3, recent trials with dates, URLs, decisions and findings | recent_query, evaluation.run.live | [Live query, five titles and refetch](../artifacts/evaluation/phase6-pubmed.json), [manual inspection](evaluation.md) | No eligible article in sample | Complete |
| Validate inputs and outputs and treat sources as data | models.py, reviews.py, semantic.py | [Security tests](../tests/test_phase6.py), test_unverified_and_injection | Pattern checks cannot catch every attack | Complete |
| Distinguish empty results, retryable failures, bad inputs and credentials | retrieval/pubmed.py, provider.py, gmail.py | [Failure matrix](reliability.md), timeout and HTTP transport doubles | Mocked faults, no deliberate provider disruption | Complete |
| Evaluation table with normal, weak, ambiguous, empty, API, approval and rejection scenarios | evaluation package and tests | [Measured scenarios](reliability.md), [test summary](../artifacts/evaluation/phase6-reliability.json) | Simulations labeled separately | Complete |
| Normal trace in LangSmith or Opik with spans, tools and timing | evaluation/traces.py | [AWS US readback](../artifacts/evaluation/phase6-external.json) confirmed 12 spans including four local model calls | Private workspace access required | Complete |
| Failure or revision trace, retries, error categories, tokens and action status | metrics.py, evaluation/traces.py | [AWS US revision](observability.md) confirmed 10 spans, one controlled rejection and successful correction | No approval or delivery in either demo | Complete |
| Private repository, dependency lock, prompts, safe configuration and setup | pyproject.toml, uv.lock, .env.example, README | Frozen runs, lint and integrity checks | Private candidate submission remains separate | Complete |
| Design rationale, limitations, alternative and investigated improvement | [Architecture](architecture.md), [evaluation](evaluation.md) | Correlated errors, typed veto, exact same-five public replay | No broad clinical accuracy claim | Complete |
| Disclose AI coding assistance | [Disclosure](ai-assistance.md) | Records candidate versus Codex actions | Independent understanding still to demonstrate | Complete |
| Present 5–10 minute walkthrough and defend design | [Candidate exercises](learning/phase-6.md) | Preparation material available | Candidate presentation not observed | Pending |

### Optional stretch work

| Requirement | Location and evidence | Limitation | Status |
| --- | --- | --- | --- |
| Streamlit interface | [Phase 7 workstation](phase-7.md) | Read-only human review with CLI handoff | Implemented |
| Claude Skill plus PubMed connector and one-page brief | No connector execution claimed | Separate optional task | Pending |
| Claude screenshots, prompt revision and two citation checks | Public API checks are separate | No Claude evidence | Pending |

### Additional engineering objectives

| Objective | Verification and evidence | Limitation | Status |
| --- | --- | --- | --- |
| Separate development and held-out benchmarks with annotated spans | [Frozen references](../evaluation/README.md), [per-class metrics](evaluation.md) | Candidate annotation review required | Partial |
| Protect personal observations and recover a pending human decision | [Real checkpoint recovery](phase-5.md), process test | Manual recovery only | Complete |
| Record candidate receipt locally using existing reconciliation | [Personal command](../README.md#record-the-completed-delivery) | [Candidate confirmation recorded](../artifacts/evaluation/phase6-delivery.json) | Complete |
| External trace isolation | [Metadata tests](../tests/test_phase6.py) and [regional transport tests](../tests/test_trace_regions.py) | Fault paths use doubles | Complete |
| Keep previous regression evidence intact | [239 passes including all 206 earlier tests](../artifacts/evaluation/phase6-reliability.json) | Unit tests cannot estimate generalization | Complete |

## Phase 5 final acceptance

H01–H07, G01–G06 and V03 have a [live demonstration](phase-5.md) in addition to the historical test-stage evidence below. Manual recovery, human approval and provider acceptance were verified against local state. Receipt and the content match are candidate observations. The separate confirmation timestamp is now recorded.

## Phase 5 checkpoint before candidate demonstration

| IDs | Implementation and evidence | Outstanding |
| --- | --- | --- |
| H01–H07, A05 | [LangGraph review](../src/medlynx/workflow.py), [snapshot and typed decisions](../src/medlynx/approval.py), [restart evidence](../artifacts/evaluation/phase5-interrupt.json) and [tests](../tests/test_approval.py). Changes reverify, scope changes retrieve, rejection stops | Real reviewer action on the final message pending |
| G01–G06 | [Desktop OAuth and Gmail](../src/medlynx/gmail.py), [transactional ledger](../src/medlynx/ledger.py), [mock transport tests](../tests/test_gmail.py). Manual reconciliation, no resend on uncertainty | Real consent, acceptance ID and personal receipt unverified |
| F01–F07, C01–C04 | Critic failure and injection block review. Failed scope changes clear active evidence. Duplicate commands, timeouts, crashes and concurrency tested | Trust in local storage and reviewer identity remains necessary |
| R01–R05, A01–A04, A06, E01–E07, S01–S06, V02 | All 132 previous tests retained. Real embedding and public PubMed regression plus local Qwen review replay | Unseen clinical accuracy remains unmeasured |
| D01–D04, D07 | [Setup](gmail.md), [acceptance report](phase-5.md), [evaluation](evaluation.md), [mentorship](learning/phase-5.md), [disclosure](ai-assistance.md) | Candidate demonstration, V03 live self-delivery and final audit remain open |

The Phase 5 implementation was committed locally as `9d528a8`.

## Phase 4 checkpoint

| IDs | Evidence and status | Remaining boundary |
| --- | --- | --- |
| A02, A06, E01–E07 | Real local Qwen ran on eight records. [Call log](../artifacts/evaluation/phase4-hybrid.json), [preflight](../scripts/local_preflight.py), [screening tests](../tests/test_screening.py) | Generated readings can veto verification. Decisions use the original policy. No validation of generalization to arbitrary abstracts |
| A03, S01–S05, C01–C02 | [Critic](../src/medlynx/agents/critic.py) checks provenance, eligible rows, attribution, quotations, labeled counts, mixed findings, unsupported claims, statistics and limitations. [Adversarial tests](../tests/test_critic.py) | Controlled language, shared eligibility patterns, no open-ended semantic guarantee |
| A04, A05, C03–C04 | [Typed findings](../src/medlynx/reviews.py), [bounded routing](../src/medlynx/workflow.py) and [before and after](../artifacts/evaluation/phase4-revision.json). Successful repair, invalid review, restart and exhaustion tested | Full evidence and all rounds stay local. No automated recovery from interrupted processes |
| R01–R05, S06, V02, F01–F07 | Earlier 91 tests retained. Real ranking and live PubMed regression passed. [Model boundary tests](../tests/test_semantic.py) simulate faults. Partial searches remain partial | Live hybrid PubMed performance unassessed. No hosted model or trace |
| D01–D04, D07 | [Report](phase-4.md), [study guide](learning/phase-4.md), [AI disclosure](ai-assistance.md), [evaluation](evaluation.md) | Candidate demonstration and final audit pending |

Phase 4 was approved and committed locally as `559c52c`. The Phase 5 section above tracks subsequent human review and Gmail work.

## Phase 3 checkpoint

| IDs | Status | Evidence |
| --- | --- | --- |
| R01, R03, R05, A01, A05 | Implemented for fixed-scope single-source runs. Retrieval grounds deterministic drafts. Scope clarification is a terminal request to rephrase. | workflow.py, test_workflow.py, [synthetic run](../artifacts/evaluation/phase3-synthetic.json) |
| A02, E01–E07 | Offline eligibility demonstrated, including reason and passage provenance, independent thresholds, missing and conflicting data. Real local LLM quality unverified. | agents/extraction.py, agents/eligibility.py, screening.py, test_screening.py |
| A03, S01–S05 | Included-only table and cited draft, mixed counts, missing statistics and incompatible outcomes retained separately. Independent Critic checks pending. | agents/summarizer.py, test_assessment_oracle_and_cited_draft |
| S06, V02 | Live bounded sample and local replay verified. No eligible studies in the three-record replay. Broader live search evaluation pending. | [initial run](../artifacts/evaluation/phase3-pubmed.json), [replay](../artifacts/evaluation/phase3-replay.json) |
| A06, F01–F07 | Prompt and retry budget in provider.py. Local-only model, typed validation, source isolation, prompt-injection case and tracing suppression tested. No guarantee of semantic correctness. | test_screening.py, test_workflow.py |
| D01–D04, D07 | Lock updated, setup and learning notes maintained. Observed extraction and checkpoint failures investigated. Final audit pending. | [Evaluation](evaluation.md), [learning guide](learning/phase-3.md) |

The candidate conditionally approved Phase 3. Local checkpoint `14c8d1d` preserves the deterministic baseline. Phase 4 addresses the outstanding local inference and Critic work above.

## Phase 2 baseline and original roadmap

| IDs | Scope | Phase | Evidence and status |
| --- | --- | --- | --- |
| R02, R04, V02 | Live search, dates, original evidence, IDs and URLs | 2 | Verified through [PubMed CLI metadata](../artifacts/evaluation/pubmed.json) and test_real_pubmed |
| R03 | Local semantic retrieval | 2–3 | Retrieval verified through [index](../artifacts/evaluation/index.json), [rankings](../artifacts/evaluation/synthetic.json) and test_real_ranking_and_persistence. Generation pending |
| R05, A01 | Source separation and Search Agent | 2–3 | Explicit single-source routing, typed results and isolation tests verified. Combined presentation and question interpretation pending |
| F01–F05 | Validation, timeouts, retry, empty and partial states | 2–6 | Verified at retrieval boundary in test_pubmed.py, test_search.py and test_synthetic.py. Other agents pending |
| F06–F07 | Injection and secret handling | 2–8 | Retrieval treats text as data. Mock error redaction and ignore checks passed. Agent, OAuth and trace controls pending |
| D01–D02 | Reproducible setup and safe configuration | 2–8 | Lock, environment, example config and model download verified on Windows. Prompt files and clean final submission test pending |
| R01, A02–A03, A05–A06, E01–E07, S01–S06 | Question handling, rules, evidence tables and synthesis | 3–4 | Pending, including the three example answers |
| A04, C01–C04 | Critic and bounded revision | 4 | Pending |
| H01–H07, G01–G06, V03 | Human approval, durable status, Gmail | 5–6 | Pending |
| V01, O01–O02 | Complete evaluation and monitored normal and failure runs | 6 | Retrieval checks only. No LangSmith or Opik traces yet |
| D03–D07 | Decisions, tested improvement, walkthrough and AI assistance | 2–8 | [Initial decisions](architecture.md), [investigation](evaluation.md) and [disclosure](ai-assistance.md) available. Final audit and candidate demonstration pending |
| X06, X01–X05 | Optional Streamlit and Claude work | 7–8 | Deferred until mandatory verification |

Each subsequent phase requires approval and evidence before advancing.
