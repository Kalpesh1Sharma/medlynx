# Phase 6 acceptance report · 20 December 2026

**Phase 6 accepted by the candidate.** LangSmith AWS US returned both complete demonstration traces. The repository remains private. No additional email was sent.

## A. Phase 5 closure

Local checkpoint `9d528a8` preserves the approved implementation. The candidate manually reopened a saved thread after losing terminal scrollback. The approved version, digest, run, approval and delivery identifiers agreed across the workflow and ledger. Gmail acceptance, a recorded provider ID and a null error were confirmed locally. The candidate personally reported matching inbox content. [Reconciliation](../README.md#record-the-completed-delivery) was completed by the candidate and verified in the ledger at 06:38:58 UTC on 20 December 2026. No automated mailbox reading or automatic crash recovery occurred. See [reduced evidence](../artifacts/evaluation/phase6-delivery.json).

## B. Implementation and changed files

- [Evaluation commands](../evaluation/__main__.py), [runner](../evaluation/run.py), [data adapter](../evaluation/data.py), [scorer](../evaluation/score.py), [Critic suite](../evaluation/challenge.py), package initializer and [annotation protocol](../evaluation/README.md) add a bounded evaluation path. Development and held-out JSON are separate from the assessment.
- [Recognition](../src/medlynx/agents/extraction.py) and [Critic](../src/medlynx/agents/critic.py) address shared polarity errors and two safe wording variants. [Record and dataset validation](../src/medlynx/models.py) allows an undated record in screening while protecting the original index contract.
- [Model readings](../src/medlynx/semantic.py) and [provider](../src/medlynx/provider.py) separate timeout telemetry and bounded public input sizes. [Workflow](../src/medlynx/workflow.py) and [metrics](../src/medlynx/metrics.py) time nodes and tools without logging contents.
- [Tracing](../evaluation/traces.py) uses existing HTTPX for a tightly constrained LangSmith export. The four agents, approval gate and Gmail journal remain in place. [Privacy tests](../tests/test_phase6.py), [endpoint tests](../tests/test_trace_regions.py), pytest import configuration, ignore rules and the environment example support verification. No runtime dependency or new weights were added. A one-off local PDF reader was used to check the original brief.
- [README](../README.md), [architecture](architecture.md), [evaluation](evaluation.md), [reliability](reliability.md), [traceability](requirements-traceability.md), [security](security-and-privacy.md), [observability](observability.md), [AI disclosure](ai-assistance.md), [mentorship](learning/phase-6.md) and [reduced reports](../artifacts/evaluation/) document decisions and results.

## C. Independent evaluation

The [full result tables](evaluation.md) give confusion matrices, denominators, precision, recall, F1, field scores, evidence spans, error categories and timings. All eight original classifications and six cited event fractions matched. Both modes reached 10/10 on development and 20/22 on held-out cases. Held-out macro F1 was 0.9084. Include precision was 5/5 and recall 5/6. Both missed mixed ages and lottery assignment. Field-set accuracy was 174/176 and exact emitted witness agreement was 171/174.

Held-out rules took 910 ms in total. Hybrid took 25,255 ms including 34 local Qwen attempts, eight retries and no timeouts. Five hybrid cases blocked. Qwen identified the implicit lottery assignment, but the corroboration rule could not validate it. No measured classification gain. The reference author and evaluator are the same AI assistant. Review the [representative cases](../evaluation/README.md) personally before accepting the labels.

## D. Live PubMed

The [public result](../artifacts/evaluation/phase6-pubmed.json) records the exact question, rolling five-year query, all titles, dates, URLs, decisions, witness offsets and timings. On 20 December 2026 the search returned 51 matches. All five retrieved articles had abstracts. Five model readings completed with no retry. Three exclusions and two unresolved records left no eligible evidence. All five PMIDs matched an independent refetch by identifier. [Manual inspection](evaluation.md) documents an unresolved age criterion and a missed treatment comparison in SMARTEST. The bounded search is not systematic.

## E. Critic robustness

The [initial challenge](../artifacts/evaluation/phase6-critic-before.json) detected 13/16 faults and rejected 2/3 valid controls. With the new checks the [repeat](../artifacts/evaluation/phase6-critic-after.json) detected 16/16 and rejected 0/3. A one-time corruption was corrected after one revision. Persistent failure stopped after three reviews. These are targeted development results. Selected raw-token checks are independent, but shared policy, recognition and Qwen dependencies remain.

## F. Observability

The [local trace preview](../artifacts/evaluation/phase6-local-traces.json) records a 9,087 ms hybrid workflow with four actual Qwen calls and 12 spans under local ID `cb5a9f02-6a97-4a74-8194-ebe0cb205605`. Local ID `8325da1c-dd13-40e7-be7c-51756b930cea` records a 76 ms, ten-span rules workflow with one deliberately rejected draft and one successful repair. The demo corpus contains only two development records. Neither workflow sought approval or sent mail.

The exporter incorrectly used GCP US for an AWS US key. The same file key received 403 on GCP US and worked on AWS US without a workspace override. The AWS project and prior IDs were checked for partial ingestion before publishing. `LANGSMITH_ENDPOINT` now selects one of two allowlisted HTTPS origins, with AWS US as the project default. See the [diagnosis and private navigation instructions](observability.md).

[Authenticated readback](../artifacts/evaluation/phase6-external.json) confirmed the hybrid success `869c359e-5406-43ca-a028-bce306e94534` (12 spans, 8,841 ms, four local model calls) and rules revision `e30f3c43-f32d-4ff7-a584-147c415a8b2e` (10 spans, 71 ms, one controlled rejection then a clean review). A transient 404 on the revision was resolved by reading the existing trace. All 22 GETs succeeded on follow-up, with no duplicate publication. The exporter now waits longer for new spans to become readable.

## G. Reliability and engineering investigation

[Required scenario table](reliability.md). The strongest walkthrough example is a shared false inclusion despite a verifier agreeing. Show DEV03, the original positive interpretation, the independent contrary wording check and the new blocking issue. Explain why a second pass through the same extractor did not protect the first draft. The live-size problem is a second measured improvement. [Initially](../artifacts/evaluation/phase6-pubmed-initial.json) only one of five public abstracts reached Qwen. With a larger bounded public context and allocation parsing, [all five original records](../artifacts/evaluation/phase6-pubmed-replay.json) received accepted readings on replay. The new live result set differed by one record, so the fixed replay matters.

## H. Automated verification

[239 passed](../artifacts/evaluation/phase6-reliability.json) including all 206 prior cases and 33 regional export and readback cases. No failures or skips with both opt-ins. The offline suite passed 237, skipping live PubMed and real MiniLM. The Qwen measurements ran separately. Ruff checks, formatting, dependency compatibility and lock validation passed. Both original assessment hashes matched. No new credentials, databases or screenshots belong in the private evidence set.

## I. Readiness and next checkpoint

The candidate visually confirmed the live traces and reran publication. The saved rerun shows both modes verified and confirmed. See [maintenance and evidence](observability.md). Sanitized dashboard screenshots and the candidate-led presentation remain outstanding. The local benchmark needs candidate annotation review. Optional Claude connector and UI work remain deferred. This is a single-user assessment prototype with limited English recognition, controlled synthesis, a small corpus and trusted local storage. No clinical validity, production readiness or exactly-once Gmail delivery is claimed.

Local checkpoint `0eadbb6` records Phase 6. Its subject is `feat(evaluation): benchmark hybrid screening and add privacy-safe LangSmith trace export`. The original evidence preserves the 239-test run. Closure adds project and ancestry mismatch regressions for the v2 reader. All 241 tests passed with real MiniLM and PubMed enabled in 30.66 s.
