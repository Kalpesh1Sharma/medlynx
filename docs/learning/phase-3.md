# Phase 3 study guide · From abstract to cited draft

Medlynx now screens retrieved abstracts, explains decisions and produces a cited draft. Start with [the synthetic report](../../artifacts/evaluation/phase3-synthetic.json). Read the actual evidence in the local CLI report described in the [README](../../README.md). Compare one study's rank, extracted observations, verdict and presence in the draft.

```text
Question → validate → Search Agent → Eligibility Agent once per record → Summarizer → stop
                        ↓                    ↓                             ↓
                     retrieved text     verified observations           cited draft
                        └───────────── SQLite checkpoints ────────────────┘
```

## 1. Extracting evidence

**Beginner.** Highlight the sentence telling you the number enrolled. If you see 12 events among 120 people, neither number necessarily tells you the size of the whole trial. SYN003 never gives the required total.

**Early-career engineer.** [recognize](../../src/medlynx/agents/extraction.py) reads publication metadata and original sentences. Each Observation records a field, a strictly typed value, a source field and its exact text. Look at TOTAL, written_total and PER_ARM. The parser checks negative design expressions before positive ones. Changing an identifier cannot change the rule.

**Senior engineer.** A recognizer is a limited English grammar. It can miss implicit facts and misread negation, historical references or subgroups. Quote membership establishes provenance, not entailment. Screening reports unresolved or conflicting facts. The public records exposed two gaps. A written total needed parsing, and two distinct sentences were necessary to establish background metformin and a different randomized comparison. See [the replay](../../artifacts/evaluation/phase3-replay.json). More general extraction needs an adjudicated evaluation set and measured error rates.

**Debugging exercise.** Read test_per_arm_is_never_a_total. Why would treating a 30-person arm as the total change a 60-person trial's outcome? Try a variant with a missing total in an independent test, preserving the original assessment.

## 2. Separating facts from decisions

**Beginner.** Think of three trays. A known failed rule goes to Exclude. A missing answer with no known failure goes to Needs Review. Only a complete pass goes to Include.

**Early-career engineer.** [screen](../../src/medlynx/agents/eligibility.py) obtains observations and [decide](../../src/medlynx/screening.py) groups values by field. An empty set signals missing evidence. A set with conflicting values signals ambiguity. The policy requires year ≥ 2015 and total > 50.

```python
if failed:
    verdict = "Exclude"
elif missing or conflicts or issues:
    verdict = "Needs Review"
```

**Senior engineer.** Keep deterministic policy independently testable. A contradiction within one rule is unresolved. An independent confirmed exclusion still wins. SYN005 is excluded on animal evidence even though other facts are missing. SYN006 tests the difference between strict and inclusive comparison. These are assessment criteria only.

**Debugging exercise.** Predict the result for 2014 with an unknown total, then 2015 with an unknown total, then 2015 with 51 participants. Compare against test_boundaries. Explain why zero and missing are different.

## 3. What the language model can do

**Beginner.** Optional local inference asks another reader to extract facts and copy supporting sentences. Python makes the decision. The captured runs used the offline reader only.

**Early-career engineer.** [Extractor, Ollama and verify_proposals](../../src/medlynx/provider.py) define the contract and the loopback HTTP adapter. Structured output is validated with Pydantic. A proposed field, type, value and exact sentence must agree with a recognized observation. A bad answer gets one correction within a shared two-attempt budget. Inspect test_unverified_extraction and test_correction_and_skip.

**Senior engineer.** This design treats the model as a conservative additional check. It can send a candidate inclusion to review but cannot expand recognition on its own. That limits recall and may reject legitimate alternate quotations. Calls are skipped when rules already exclude or cannot resolve a study. No model tools, hosted inference or ambient proxy settings are used. An untrusted local listener remains a risk. Real latency and model agreement have yet to be measured. The Fake and MockTransport tests verify application behavior, not model competence.

**Debugging exercise.** In the independent provider test, keep the correct quotation but supply the wrong sample size. Then keep the number and use an unrelated sentence. Both attempts should end in review, with the original observed total intact.

## 4. Constructing a cited draft

**Beginner.** Put each included trial in its own row. Compare its two arms. If some trials show more events and others fewer, say so. Keep different endpoints and durations separate.

**Early-career engineer.** [summarize, evidence_row and event_counts](../../src/medlynx/agents/summarizer.py) require the matching included decision and a single source. The code checks that arm sizes sum to the total and event counts are possible. Original result sentences remain accessible. Unknown counts are left unresolved. The renderer compares exact fractions and cites stable IDs.

```python
a = Fraction(c.metformin_events, c.metformin_n)
b = Fraction(c.comparator_events, c.comparator_n)
directions.add((a > b) - (a < b))
```

**Senior engineer.** Exact fractions avoid rounding direction errors. Counting direction is descriptive and cannot establish significance or causality. No pooling is performed. A deterministic template avoids free-form number transcription but recognizes only a subset of reporting formats. A valid citation can still support an incorrect interpretation. Independent Critic review remains future work.

**Debugging exercise.** Read test_impossible_counts_fail. Predict what 41 events in 40 people does to this two-arm participant-count template. Explain why a recurrent-event study could require a different data model.

## 5. Orchestration and failure routing

**Beginner.** LangGraph decides which step runs next. A successful empty search stops early. A search with three studies that all fail screening still produces three explanations.

**Early-career engineer.** Follow [build_graph](../../src/medlynx/workflow.py) from START through validate, fetch, evaluate and compose. The graph repeats screen until the number of decisions equals the number of hits. Each record is screened once. The following filter is the boundary before summarization.

```python
eligible = [(hit.record, d) for hit, d in pairs if d.verdict == "Include"]
```

**Senior engineer.** Conditional edges encode control flow. No LLM controls routing. Fixed scope and query construction keep free text out of PubMed in the workflow. Partial retrieval allows a restricted analysis and retains its partial status. Failed extraction has explicit issues and can preserve other eligible rows. A simple Python loop would have fewer dependencies. Checkpointing and the planned revision and human interruption paths justify the graph. The workflow has no side-effect node for email.

**Debugging exercise.** Compare test_route_and_reopen, test_zero_eligible and test_bad_provider_preserves_successes. Draw the visited nodes for each. Explain why failed, empty and no_eligible cannot be collapsed into a single response.

## 6. Persisting work

**Beginner.** SQLite is a local notebook. A run ID identifies a saved workflow. The show command reads a previous result without searching again.

**Early-career engineer.** [execute](../../src/medlynx/workflow.py) associates a UUID with the graph thread. The checkpointer stores each completed step. Pydantic models become JSON at the graph boundary and are validated again when read. The original direct serialization produced warnings about lists where strict tuples were required. The test suite now checks round trips.

**Senior engineer.** Synchronous checkpoint writes trade speed for recoverability. Serializing repeated decisions grows storage and CPU work with corpus size. A larger system could store immutable evidence separately and checkpoint references. SQLite files contain full evidence and questions. Keep them private. Reading saved state does not guarantee safe execution resumption or exactly-once external actions. Those are separate future requirements.

**Debugging exercise.** Use the README run and show commands in separate terminals. Compare run ID, retrieval timestamp, decisions and draft. The CLI invocation duration can change. The saved facts should remain identical.

## Interview practice

| Level | Question | Reference answer |
| --- | --- | --- |
| Beginner | Why did SYN007 rank first but fail? | Similarity retrieves related content. Observational treatment selection fails the randomized design requirement. |
| Beginner | Is Needs Review a weak exclusion? | No. Required information is unresolved and no definite exclusion applies. |
| Implementation | Which component determines whether 50 qualifies? | screening.decide applies a strict greater-than comparison. |
| Implementation | What prevents a fabricated sample size from entering the draft? | Optional model proposals must match independent observations, and the renderer validates arm totals. Recognition itself can still be wrong. |
| Failure | What did replay uncover? | Written numbers needed an explicit per-arm guard. Checking only final verdicts would have missed the incorrect second total. |
| Failure | What happens when the model cannot connect? | Bounded retries end with an explicit extraction issue and review. Other decisions are preserved. |
| Senior | Which component owns each responsibility? | LangGraph routes nodes, an optional LLM proposes evidence, deterministic Python enforces policy, and SQLite persists state. |
| Senior | What would you improve first? | Evaluate recognition on independently annotated real abstracts, measuring false inclusions and missed evidence before broadening supported wording. |

## Teach-back

Explain SYN003 and SYN006 without quoting the code. Then trace one included record through a stored run. Explain why the first live run and local replay differed even though their evidence was identical. Finally, state which components actually ran and which were simulated.

Covered in code are retrieval, screening, drafting and checkpoint inspection. Model performance, Critic review, approval, delivery and independent candidate mastery remain unverified.
