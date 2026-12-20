# Phase 6 candidate lab · Explaining evidence and failure

Use the [measured results](../evaluation.md), [scenario table](../reliability.md) and [original requirements map](../requirements-traceability.md). Run commands from the repository root. No evaluation command sends mail.

## Level 1 · Start with one mistake

Imagine a teacher preparing a practice set and a separate exam. Here [development.json](../../evaluation/development.json) is the practice set. [heldout.json](../../evaluation/heldout.json) is the exam. Each answer key pairs an expected decision with sentences explaining why. An answer key can be wrong. AI wrote this one, so the candidate must check it. A clinical expert did not establish ground truth.

The original eight all matched. That still left two errors on the 22 new exam records. HOLD07 mentions adults and children together. The program excluded it. The answer key asks for review because we cannot isolate adults. HOLD20 describes a fair lottery. The answer key accepts this description of random assignment. The software asked for review. Changing the parser after seeing these answers and grading the same exam again would make the result look better without testing a new case.

A unit test checks one operation, like calculating precision. An integration test checks cooperating parts, like the local index and embedding model. An end-to-end run starts at the question and follows the real graph. Some runs use simulated failures. A long list of passing checks tells us what behavior was exercised. It does not tell us how frequently the model will be right on new studies.

Think of a log as a note about an event, a metric as a measured number and a trace as the timeline of a single request. A span measures one part of that timeline. The root ID connects the parts. In the revision example the Critic rejected the first draft and verified the next. The local file lets you inspect that path before sharing anything externally.

## Level 2 · Follow the Python data

### Run and inspect

```powershell
uv run --frozen python -m evaluation original
uv run --frozen python -m evaluation benchmark --split development --mode rules
uv run --frozen python -m evaluation benchmark --split heldout --mode hybrid
$bench = Get-Content -Raw .medlynx/evaluation/phase6-heldout-hybrid.json | ConvertFrom-Json
$bench.metrics.expected_by_actual | ConvertTo-Json -Depth 5
$bench.metrics.class_metrics | ConvertTo-Json -Depth 5
$bad = $bench.results | Where-Object { $_.id -eq "HOLD20" }
$bad
uv run --frozen python -c "from pathlib import Path; from medlynx.workflow import execute; r=execute(run_id='$($bad.run_id)',db=Path('.medlynx/assessment.sqlite')); print(r['decisions']); print(r['model_calls'])"
```

The held-out run uses real local Qwen. You can inspect the captured metrics without rerunning by reading `artifacts/evaluation/phase6-heldout-hybrid.json`. Full saved runs are private to the originating machine. Start in [data.source](../../evaluation/data.py). Identify which fields reach the model. Locate the point in [run.benchmark](../../evaluation/run.py) where the annotated record and completed output first reach the scorer. [score.assess](../../evaluation/score.py) separately checks extracted values, exact spans, model readings and drafted rows.

### Read the matrix by hand

Rows are reference decisions and columns are predictions. Both modes produced the following counts.

| Reference | Include | Exclude | Needs Review |
| --- | ---: | ---: | ---: |
| Include | 5 | 0 | 1 |
| Exclude | 0 | 8 | 0 |
| Needs Review | 0 | 1 | 7 |

The diagonal contains 20 correct decisions out of 22. Treat Include as positive. Five true positives were correctly included. No false positives entered synthesis. One false negative was held for review. Sixteen true negatives stayed outside inclusion. HOLD07 counts as a binary true negative and a three-class error. That is why you need the full matrix.

- Precision asks how many proposed inclusions were right. TP/(TP+FP) gives 5/5.
- Recall asks how many eligible studies were found. TP/(TP+FN) gives 5/6.
- F1 balances these measures. The equivalent count formula 2TP/(2TP+FP+FN) gives 10/11.
- Macro F1 gives Include, Exclude and Needs Review equal weight. Their mean is 0.9084. [classification](../../evaluation/score.py) returns null for a zero denominator. An undefined metric cannot be interpreted as perfect performance.

Read HOLD20 again. Qwen interpreted the lottery correctly, twice. The deterministic validation requirement prevented promoting that reading. Across the sample, 12/34 readings were unsupported by the runtime, while 10/34 disagreed with the reference. The application made two classification errors, not twelve. An application decision, a model response and a verified answer have different denominators.

### Inspect revisions, spans and delivery

```powershell
uv run --frozen python -m evaluation critic
(Get-Content -Raw .medlynx/evaluation/phase6-critic-after.json | ConvertFrom-Json).loops | ConvertTo-Json -Depth 5
uv run --frozen python -m evaluation traces
$demo = Get-Content -Raw .medlynx/evaluation/phase6-local-traces.json | ConvertFrom-Json
$demo[1].trace.spans | Select-Object name, parent_run_id, error, outputs
```

The first command tests both a one-time failure and an exhausted two-revision budget. Follow the IDs from the root to the Search Agent and its Qdrant tool. [metrics.timed](../../src/medlynx/metrics.py) captures durations in the current context. [traces.build](../../evaluation/traces.py) constructs a new allowlisted object. Check the actual serialized request assertions in [test_phase6.py](../../tests/test_phase6.py).

Use the [private AWS US review instructions](../observability.md) to locate both existing roots. The same key received 403 on GCP US and succeeded on AWS US. Explain how the [endpoint tests](../../tests/test_trace_regions.py) prevent a redirect or malformed setting from forwarding a credential. Compare the first 404 on the revision with the later authenticated reads. Avoid rerunning publication when a write may already have succeeded.

```powershell
(Get-Content -Raw artifacts/evaluation/phase6-external.json | ConvertFrom-Json).traces |
    Select-Object mode, trace_id, spans_checked, critic_findings, initial_readback_http, follow_up_http
```

For the existing real self-delivery, inspect only the ledger fields below. Receipt reconciliation is complete. Explain why its timestamp differs from Gmail acceptance. Compare the v2 project and ancestor checks in `traces.readback` with a simple HTTP success check. Never repeat approval to obtain a screenshot.

```powershell
$id = 'b3c7e1f4-7287-4379-859e-1c930854d174'
$ledger = uv run --frozen medlynx delivery --run-id $id | ConvertFrom-Json
$ledger | Select-Object status, completed_at, receipt_confirmed_at
```

## Level 3 · Defend the design

**Leakage and uncertainty.** The original eight taught the system its output vocabulary. Repeated prompt changes on those cases create overfitting risk. The frozen set uses different cases but shares templates and an AI author. It supports a small engineering comparison. It cannot validate clinical accuracy. A single additional missed positive would move recall by one sixth. Repeated model attempts are correlated and retry-inclusive timings include cold-start effects. Never count retries as independent patients, papers or trials.

**Independence.** [critic.check](../../src/medlynx/agents/critic.py) reruns shared recognition. DEV03 exposed a common polarity error. The token window supplies a second way to identify contrary wording even if upstream facts agree. It can still miss clauses outside its window. Compare a second language model, an independent clinical abstraction review and stricter rule enforcement in terms of recall, cost, privacy and error correlation.

**Distributed tracing.** A graph crossing network or process boundaries needs a common trace ID and parent span IDs. Here the hierarchy is assembled after execution from local intervals. Nested tool time is already included in the agent span. Do not sum parent and child durations. Metadata allowlisting prevents new state fields from flowing out by default. Redaction tries to find and remove known sensitive values after collecting them and can miss a new field. Even timing and counts reveal activity, so only invented demonstrations are eligible. A rejected trace must never trigger screening or delivery again.

**Reliability and latency.** The held-out hybrid run took 25.255 seconds versus 0.910 seconds for rules. Accuracy was identical but Qwen supplied a second interpretation and increased blocking. The public sample exposed a byte cap that skipped four records. Increasing bounded context kept whole abstracts. Blindly truncating could remove the only negation or outcome. Replaying the prior records separated behavior changes from the changing relevance order.

**Recovery.** Manually looking up a saved thread after scrollback loss demonstrates durable storage. Automatic crash recovery would require detecting incomplete work and safely resuming it. The ledger commits before Gmail. A process could die after Gmail accepts but before the response ID is persisted. An at-most-once attempt strategy leaves uncertainty in exchange for avoiding duplicate sends. Gmail acceptance, candidate-observed receipt and an automated mailbox check are three different claims. Only the first two have evidence.

## Practice before the panel

1. Review the nine suggested [reference annotations](../../evaluation/README.md). For each one write the decisive passage and a competing interpretation if one exists. Record disagreements without editing the frozen key.
2. Reconstruct the Include confusion counts from the JSON without looking at the matrix. Explain why HOLD07 disappears from binary errors.
3. Show why the Critic accepted the old DEV03 draft. Locate the independent veto, then trace an invented p-value through both revision branches.
4. Locate one real source URL and its witness offsets in the live report. Explain why metformin in an existing medication list does not establish a randomized treatment arm.
5. Answer these interview questions aloud. Which errors can the same model repeat? Why is a blocked verified-looking draft a useful test? What evidence would establish external trace ingestion? What happens if a Gmail response disappears? How would you obtain new independent labels after using a holdout case for development?

A practical seven-minute explanation spends one minute on scope and source separation, two on the agents and mixed findings, two on DEV03 and the alternative of a second model, one on the observed Gmail ledger and one on the two authenticated trace results. Do not present a local preview as a hosted trace.
