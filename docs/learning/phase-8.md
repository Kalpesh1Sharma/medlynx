# Technical panel preparation

Use this as a practice document. The candidate has not been assessed on these answers. Speak in your own words and distinguish the system's behavior, Codex-assisted work and the actions you personally performed. Start with [seven diagrams](../system.md), [the actual results](../phase-8.md) and [disclosure](../ai-assistance.md). Paths below are relative to `src/medlynx` unless prefixed by `/` for the repository root.

## Level 1 · Complete beginner

A research question fixes what counts as evidence. Retrieval locates records. Screening decides whether each record belongs. A cited summary says which facts came from which included records. The Critic checks that report. A person controls the separate decision to send. A model can be confident and wrong. Start by finding the source words behind each number.

### 1. Why does the system have four agents?

Retrieval finds text, Eligibility explains selection, Summarizer builds rows and Critic checks them. Each has a constrained responsibility. LangGraph connects them. Read `workflow.build_graph`. **Follow-up** Which step can access Gmail?

### 2. What does RAG mean here?

Retrieval-augmented generation uses located records to construct an answer. Here the final text is rendered from structured evidence. The optional model interprets selected source passages. Read `agents/search.search` and `agents/summarizer.summarize`. **Follow-up** What changes when the corpus changes?

### 3. Why avoid fine-tuning on eight papers?

Fine-tuning changes model weights. These eight fixtures are sufficient to test explicit rules and far too small to demonstrate generalization. Retrieval preserves the original text. See `retrieval/synthetic.SyntheticIndex`. **Follow-up** What would an independent evaluation require?

### 4. What is an embedding?

It represents a passage as numbers. Related passages often have vectors pointing in similar directions. MiniLM produces 384 values for this model. Inspect `retrieval/embeddings.Encoder.encode`. **Follow-up** Why can opposing claims have similar vectors?

### 5. Can a high retrieval score cause inclusion?

No. A mouse paper might rank first for cardiovascular vocabulary. `screening.decide` uses observed eligibility fields, never similarity. **Follow-up** Which original study proves the distinction?

### 6. Why does SYN003 need review?

The reported total is missing and there is no definite exclusion. Its wording about fewer events cannot supply enrollment. Check `Decision.missing` and the original record. **Follow-up** What if its publication date were 2014?

### 7. Why does exactly 50 fail?

The requirement is greater than 50. The lower year boundary is inclusive. Read `screening.RULES` and `/tests/test_screening.py::test_boundaries`. **Follow-up** What happens at 51 in 2015?

### 8. Why does a randomized animal study fail?

Human participation is independently required. SYN005 has mice and explicitly denies human subjects. See `agents/extraction.recognize`. **Follow-up** How should missing adult evidence interact with definite animal evidence?

### 9. What makes the synthetic findings mixed?

SYN001 and SYN008 have fewer observed events on metformin. SYN002 has more. `summarize` compares arm fractions inside each study. **Follow-up** Why would comparing raw numerators across unequal groups be misleading?

### 10. Why not combine the results?

The endpoints and follow-up periods differ. The prototype has no prespecified statistical pooling method. See `agents/summarizer.Draft` and `../answers.md`. **Follow-up** Which endpoint omits cardiovascular death?

### 11. Does verified mean medically correct?

It means the configured checks passed. Shared extraction errors or missing abstract facts can remain. See `agents/critic.check`. **Follow-up** Name a shared failure observed during development.

### 12. What can Qwen do?

In hybrid mode it proposes design and enrollment, then reads treatment comparison and counts. It may expose a disagreement. It cannot approve a report. Read `semantic.INSTRUCTIONS`. **Follow-up** Which tasks are completed entirely by Python?

### 13. Why is Gmail receipt separate from acceptance?

An accepted API request does not demonstrate what arrived in the inbox. The candidate checked personally and recorded that later. See `ledger.Ledger.reconcile`. **Follow-up** What does the recorded receipt timestamp measure?

### 14. What does reopening a run do?

`workflow.execute(run_id=...)` reads an existing checkpoint without invoking the graph when there is no reply. The CLI command is `medlynx show`. **Follow-up** How would a real pending interrupt be resumed?

## Level 2 · Engineer familiar with Python, APIs and databases

Trace one execution from `cli.run` to `workflow.execute`. Write down the type at each boundary. For every exception decide whether the system can retry, stop safely or requires a human observation.

### 15. Why both Qdrant and SQLite?

Qdrant ranks embeddings. SQLite stores the graph and an independent review journal with relational constraints. A vector score cannot enforce unique dispatch. See `SyntheticIndex.search` and `Ledger.reserve`. **Follow-up** Would SQLite with a vector extension be viable?

### 16. How is the index protected against staleness?

`SyntheticIndex.__init__` builds a version from corpus contents and embedding configuration. Search validates point identity and expected coverage before joining source records. **Follow-up** What corruption would those checks miss?

### 17. Why embed whole abstracts?

The small fictional abstracts fit the encoder limit. `Encoder.lengths` rejects overflow to avoid losing decisive text. One point per record simplifies citation. **Follow-up** How would you chunk longer articles without losing context?

### 18. Why use both ESearch and EFetch?

`retrieval/pubmed.PubMed.search` obtains ordered identifiers and total count first, then retrieves corresponding XML records. It checks expected IDs and restores order. **Follow-up** Why is a missing PMID a partial result?

### 19. How is recent defined?

`recent_query` subtracts five calendar years from the UTC search date and uses an inclusive publication range, with a February 28 fallback. **Follow-up** Can indexing changes alter the same query tomorrow?

### 20. What limits public data exposure?

`workflow.fetch` sends the constant public expression and limit. It never forwards the free-form analysis question or fictional abstracts. The retrieval-only CLI supports a different explicit query. **Follow-up** What should a user avoid putting into that CLI command?

### 21. How are failures distinguished from empty searches?

`PubMed.search` requires a valid response and zero count for empty. Invalid JSON, inconsistent identifiers and exhausted transport failures surface separately. **Follow-up** What happens if only one of five expected records arrives?

### 22. How does backoff stay bounded?

`PubMed._get` tries at most three times per stage with jitter, pacing and bounded retry-after handling. Permanent errors stop. `LocalReader.read` has two attempts total per task. **Follow-up** Why can a workflow still exceed a single HTTP timeout?

### 23. What does Pydantic guarantee?

`models.Record`, `screening.Observation` and `reviews.Review` constrain shape, identity and consistency. A structurally valid count can still refer to the wrong arm. **Follow-up** Where is independently labeled arithmetic checked?

### 24. How is an extracted claim grounded?

Observations retain field, value, exact quotation and source location. `agents/critic.check` recomputes decisions and checks verbatim witnesses. `grounded_counts` relates labeled values and denominators. **Follow-up** Why might a real sentence fail to support a specific claim?

### 25. How does the Critic detect a true citation attached to a false claim?

It reconstructs allowed statements with the corresponding ID and values. A citation whitelist alone would accept swapped results. See `test_missing_context_and_misattribution`. **Follow-up** What is the cost of restricting paraphrase?

### 26. What exactly is a LangGraph edge?

An edge routes state between functions. Conditional edges inspect validated status, remaining records or terminal outcome. See `workflow.build_graph` and `after_critic`. **Follow-up** Which route bypasses synthesis after empty retrieval?

### 27. What survives a process restart?

SQLite retains the latest state and earlier rounds, plus a separate journal of decisions and delivery. Session-only timers and active UI selection are transient. See `workflow.execute` and `/workstation/service.py`. **Follow-up** How does a checkpoint differ from automated recovery?

### 28. Why separate machine and human changes?

`workflow.critique` can ask for up to two repairs. `workflow.human` can change detail or scope twice with new verification and versions. Earlier reviewed records stay archived. **Follow-up** Why does a source change require retrieval again?

### 29. How does a browser rerun avoid duplicate execution?

`/app.py` consumes a submission token, pops the job and restores by ID on subsequent renders. A workstation file lock rejects concurrent analysis. **Follow-up** Why is this insufficient for durable delivery idempotency?

### 30. How does OAuth avoid storing a Gmail password?

`gmail.authorize` uses interactive desktop consent with a loopback callback and PKCE. A protected local refresh token allows requesting access for the send scope. **Follow-up** Why is account selection still a user responsibility?

### 31. Why does the approval hash include more than the message?

`approval.create` includes a digest of the original evidence and history alongside the versioned payload. `checked` reconstructs it with the configured recipient. **Follow-up** Does the digest authenticate the person pressing Enter?

### 32. How do traces help debug a slow workflow?

`metrics.timed` records operation intervals. Tool calls nest inside agent spans. Look at the Qwen call times and retries in `/artifacts/evaluation/phase8-traces.json`. **Follow-up** Why would summing all span durations overcount?

## Level 3 · Senior engineering and AI systems questions

Defend the system under uncertainty. State the scope of each guarantee and give a counterexample beyond that scope.

### 33. Is the architecture unnecessarily complex?

A simple loop and vector scan would work for eight examples. Explicit restartable human interrupts, auditable branches and separate reservations justify some complexity. Persistent vector indexing mainly demonstrates the requested retrieval capability. See `workflow.build_graph`. **Follow-up** What would you remove first if the assessment changed?

### 34. Does the LLM add sufficient value?

The measured held-out accuracy was identical, while hybrid took 25.255 seconds versus 0.910 and blocked five workflows. Its demonstrated contribution is disagreement detection. Keep rules as the default and require independent evidence before expanding model authority. See `/evaluation/score.py`. **Follow-up** How would you measure net reviewer effort?

### 35. Why call the Critic independent if it shares extraction code?

It is separately executed and has distinct count, prose and counterevidence checks. It shares policy, recognition and a model family. Independence is partial. `critic.contrary_passages` was added after three shared false positives. **Follow-up** What evidence would estimate residual correlation?

### 36. How can an improvement be misleading?

Development changes targeted known errors. Catching 16/16 injected faults does not establish a population sensitivity. See `/evaluation/challenge.py`. **Follow-up** Design a fresh adversarial set before changing the verifier.

### 37. Why preserve the two held-out errors?

Adjusting rules to match them would contaminate the comparison. `/evaluation/data.py` checks the frozen datasets and supplies only records to the graph. **Follow-up** How would you version a future baseline after reading these cases?

### 38. What are the positive-class precision and recall?

Five true positives, no false positives and one false negative give precision 5/5 and recall 5/6. These are small-sample estimates. See `classification` in `/evaluation/score.py`. **Follow-up** How would one extra false positive change precision?

### 39. Why report macro F1 as well as accuracy?

Average the F1 of each of the three classes equally. The measured scores 0.9091, 0.9412 and 0.8750 yield about 0.9084. Accuracy counts individual correct labels, 20/22. **Follow-up** How does the scorer handle an undefined metric?

### 40. Can a correct classification still produce a blocked workflow?

Yes. The semantic review can reject unsupported event counts even for a correctly included trial. HOLD15 illustrates that separation. See `agents/critic.check` and `/docs/evaluation.md`. **Follow-up** Which metric would you use for reviewer throughput?

### 41. Why is exactly-once Gmail delivery impossible to promise here?

A local transaction cannot include Gmail acceptance. After a committed claim, a timeout can hide successful delivery. `Ledger.dispatch` preserves uncertainty instead of retrying. **Follow-up** What information would a provider idempotency key add?

### 42. How do you handle two competing approvals?

`workflow.execute` serializes resume with a per-thread lock. `Ledger.decide` consumes a pending row conditionally. `reserve` checks the current version and uniqueness, then `claim_gmail` sets the attempt timestamp once. **Follow-up** What breaks if two machines restore independent database copies?

### 43. Why check redirects separately for OAuth and sending?

Different HTTP stacks handle tokens and Gmail. A redirected POST can disclose credentials or replay content. `gmail.TokenTransport` restricts the token destination and rejects redirection. `send_once` uses HTTPX with no retries or redirects. **Follow-up** Which SDK still has bounded retries?

### 44. How do you constrain prompt injection?

Treat source text as data, use schema-limited interpretation, reject known instruction patterns, preserve witnesses and separate action permission. `agents/extraction.INSTRUCTION` cannot recognize every attack. The model has no tools or approval route. **Follow-up** What isolates a malicious study title from browser execution?

### 45. Why did observability fail with an apparently valid key?

The original region was GCP US while the account used AWS US. The same credential worked on the matching endpoint. The later 404 was a temporary readback issue. See `/evaluation/traces.py` and `/docs/observability.md`. **Follow-up** Why retry only the read after a successful write?

### 46. Why not export complete traces automatically?

Checkpoints include private questions and can contain approval and delivery data. `traces.build` emits new allowlisted metadata for only the two invented demonstrations. **Follow-up** What could timings alone reveal?

### 47. What would you change for production?

Require identity, authorization per record, independent clinical validation, audited retention, encrypted storage, isolated workers, durable job coordination and explicit recovery. The current trust boundary is local. See `/docs/security-and-privacy.md`. **Follow-up** Which control addresses a compromised local database?

### 48. Why is a public API sample insufficient for clinical conclusions?

Fixed terminology, indexing lag, relevance limits and missing abstract facts bias coverage. SMARTEST also exposes a missed comparison. See `retrieval/pubmed.py` and the [live answer](../answers.md). **Follow-up** Design a review process for full texts and independent adjudication.

## Exercises requiring a demonstration

1. **Read code.** Trace SYN003 from `recognize` through `decide` and `compose`. Identify the exact condition keeping it out of the synthesis. Predict the outcome with a 2014 year before running the boundary tests.
2. **Read data.** Reconstruct the held-out confusion matrix directly from each report's `results` array. Mark the five blocked hybrid IDs. Explain how a row can appear in both the correct and blocked subsets.
3. **Debug with a double.** Run `uv run --frozen pytest tests/test_pubmed.py -k retry -q`. Draw the request sequence for a timeout followed by success. Find the condition preventing an extra fetch after exhaustion.
4. **Debug attribution.** Trace the mutated first row in `scripts/revision_demo.py`. Point to the independent arithmetic check and show how a prose-only correction changes the rebuild path. Never edit source fixtures to force a pass.
5. **Debug side effects.** Run `uv run --frozen pytest tests/test_approval.py -k "concurrent or process_loss" -q`. Identify the last durable timestamp in each simulated interruption and explain why replay is unsafe.
6. **Defend a choice.** In ninety seconds, compare rules, hybrid and a human second reader on the same five difficult cases. Define a measurement that could change your recommendation. Do not claim an unmeasured clinical outcome.
