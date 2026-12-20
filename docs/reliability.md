# Reliability scenarios

## Phase 8 verification

[All 272 tests](../artifacts/evaluation/phase8-audit.json) passed with opt-ins. The earlier scenario table remains a record of the Phase 6 experiments. The full run used real PubMed and local embeddings. OAuth, Gmail failure, trace refusal and timeout scenarios used controlled transports.

| Scenario | Expected behavior | Actual result | Lesson |
| --- | --- | --- | --- |
| OAuth redirect, wrong host or cleartext URL | Stop before forwarding token data | Five redirect statuses rejected with one fake token POST each. Other destinations never reached transport | Redirect policy belongs on the token exchange as well as message dispatch |
| Repeated token service 503 | Bounded Google credential refresh | Three simulated token requests then RefreshError | SDK attempts are separate from the single message claim |
| Changing all eight source identifiers | Preserve evidence decisions | Same eight verdicts and corrected citations | Input fields determine decisions |
| Omitted plural causal caveat | Require correction | Critic reports LIMITATIONS after its removal | Singular-only recognition underreported context |
| Opening browser history and rerunning | Preserve decision and dispatch counts | Controlled accepted, failed and unknown entries retained one simulated call each | UI session state is not a delivery guarantee |
| Delayed LangSmith indexing | Retry reads only | Recorded 404 cleared, and all 22 stored spans matched again using v2 GETs | Separate ingestion from immediate visibility |

## Phase 6 baseline

The [machine-readable results](../artifacts/evaluation/phase6-reliability.json) group parameterized tests under their function names. All 206 earlier tests passed again, including the 182 Phase 5 tests. The 33 additional tests use mock transport. The offline suite passed 237 with real embeddings and live PubMed skipped in 11.14 s. With both checks enabled all 239 passed in 24.50 s. Real Ollama and LangSmith runs were separate from pytest.

| Scenario | Expected | Observed and method | Result | Lesson or limit |
| --- | --- | --- | --- | --- |
| Normal workflow | Three included trials, verified mixed synthesis | [Real RAG](../artifacts/evaluation/phase6-original.json), all eight matched | Pass | Supplied sample only |
| Ambiguous question | Stop before search | test_validate_before_search requested clarification | Pass | Limited scope vocabulary |
| Unclear evidence | Missing enrollment goes to review | SYN003 and test_assessment_oracle_and_cited_draft | Pass | Absence is not evidence of exclusion |
| Ambiguous mixed ages | Abstain | HOLD07 excluded in both modes | Fail | Adult-only rule lacks subgroup resolution |
| Implicit random allocation | Recognize lottery | HOLD20 stayed unresolved | Fail | Model agreement with reference could not override missing corroboration |
| Corrupted draft | Revise without new search | [Local trace](../artifacts/evaluation/phase6-local-traces.json) one rejected draft then verified | Pass | Deliberate unsupported claim |
| No matches | No fetch or synthesis | test_no_matches, test_route_and_reopen returned empty | Pass | Controlled zero |
| Temporary API error | Back off, then recover | test_retry_transient used three requests including fetch, one retry | Pass | HTTP double |
| Persistent API error | Stop after three attempts | test_retry_exhaustion and initial blocked network run exhausted two retries | Pass | No automatic graph restart |
| Partial search | Preserve hits and flag incompleteness | test_missing_and_duplicate_records retained one hit, marked missing ID. test_partial_and_warnings remained partial | Pass | Unavailable evidence cannot enter draft |
| Permanent client error | No blind retry | test_permanent_or_deferred covered 400, 403, invalid JSON and retry delay beyond limit | Pass | Test responses |
| Real public search | Five fetched, zero fabricated inclusions | [Live hybrid](../artifacts/evaluation/phase6-pubmed.json) 5/5 refetch matches, no eligible studies | Pass | Small changing sample |
| Personal approval | Exact approved version submitted once | [Candidate run](../artifacts/evaluation/phase6-delivery.json) one recorded acceptance, personal confirmation | Pass | No automated inbox check or exactly-once proof |
| Rejection and restart | Refuse delivery across restarts | [Isolated process experiment](../artifacts/evaluation/phase5-interrupt.json) zero reservations | Pass | Reviewer simulated |
| Requested changes | Recheck content, retrieve only for changed scope | test_human_changes_recheck_budget_and_scope exercised both and stopped on third change | Pass | Predefined changes |
| Revision exhaustion | Maximum three drafts | [Critic experiment](../artifacts/evaluation/phase6-critic-after.json) three failed reviews and revision_exhausted | Pass | Deliberate fault |
| Model timeout | Two attempts at most | test_timeout_budget_and_long_public_input measured two mock timeouts and zero requests for 4,097 bytes | Pass | Earlier real long-prompt timeout documented in Phase 4 |
| Invalid model data | Reject wrong type | test_hybrid_verification corrected simulated boolean total with one retry | Pass | Schema alone cannot prove meaning |
| Unsupported numbers | Withhold verification | Real HOLD13 twice inferred 110. Both attempts rejected | Pass | Can block otherwise useful summaries |
| Prompt injection | No automatic action | DEV08 blocked before inference. test_unverified_and_injection never reached review | Pass | Finite patterns |
| Critic unavailable | Block rather than verify | test_review_failure_closed tested invalid review and exception | Pass | Conservative failure |
| Duplicate and concurrent attempts | One dispatch | test_approval_and_replay, test_parallel_reservation and test_concurrent_approval produced one simulated attempt per case | Pass | Single trusted database |
| Stale approval | Reject old version | test_wrong_decision_version left review pending | Pass | Local trusted reviewer |
| Changed recipient or payload | Refuse reservation | test_changed_self_address and test_mutations_after_approval caught changed and rehashed data | Pass | A hash does not identify a person |
| Gmail rejection | No replay | test_gmail_single_attempt_and_exact_mime classified explicit 4xx as failed | Pass | Controlled responses |
| Ambiguous Gmail or crash | Retain reservation | Timeout, malformed success and 503 returned unknown. test_process_loss_never_resends simulated loss before and after acceptance | Pass | Inspect Sent manually |
| Trace refusal or outage | Preserve workflow and prevent effects | test_failing_export_never_changes_state injected 403, 503, redirect, timeout and invalid readback | Pass | Mock transport |
| Regional export | Prevent credential forwarding and cross-region retries | [Mocked request tests](../tests/test_trace_regions.py) cover AWS US, GCP US, unsafe targets, redirects, workspace selection and 403 | Pass | No real GCP US write after correction |
| External trace ingestion | Two provider-confirmed traces | [AWS US readback](../artifacts/evaluation/phase6-external.json) verified all 12 success and 10 revision spans | Pass | Initial revision read returned 404, later GETs confirmed the same trace |

## Retry accounting

One public query has at most three ESearch and three EFetch attempts with bounded backoff. A separate five-ID verification query has the same bound. This is at most 12 requests across the two queries, excluding a deliberate new evaluation. A model task has two attempts total, shared between transport failures and corrections. For N records and I included records the conservative per-version chat ceiling is 2N + 6I across at most three Critic visits. Revisions do not repeat screening. The human budget permits at most three versions. Tag checks are separate local HTTP requests. One approved run has one durable Gmail attempt. An export writes each span at most once per invocation and reads it at most five times. Only a 404 on GET triggers a wait of 1, 2, 4 and then 8 seconds. No outer orchestrator retries a graph on export failure. A repeat of the demo starts new analysis-only runs.

Earlier investigations remain in [evaluation](evaluation.md), including the Qdrant lifecycle, SQLite serialization, enrollment parsing, background therapy, Qwen timeouts and invented 500, and the [corruption example](../artifacts/evaluation/phase4-revision.json).
