# Phase 4 study guide · Verifying a cited draft

Use the [two saved reviews](../../artifacts/evaluation/phase4-revision.json) and [graph diagram](../architecture.md) throughout. The example studies are fictional. The goal is to explain why the software accepted or rejected a particular statement.

## 1. Complete beginner

Read the first SYN001 sentence in the demonstration. It names an existing study. It also says 21 of 120 people in the metformin group had events. The evidence says 12 of 120. Even the corrupted table agrees with the bad sentence.

- **Grounding** connects a statement to the source passage. Follow the study identifier to the result sentence and the separate group-size sentence.
- **Entailment** asks whether the passage actually supports the statement. Twelve events among 120 people supports the fraction 12/120. It gives no basis for 21/120 or for saying a treatment is proven safe.
- **Independent criticism** means checking the source again. Comparing only the draft and its table misses a mistake copied into both.
- **Verification** is the decision after these checks. A successful review says the configured checks passed. It gives nobody permission to act.
- **A bounded loop** lets the writer try again twice. If all three drafts fail, the workflow stops and explains why.
- **A checkpoint** saves what happened. You can close the process, return to the saved run and read the first mistake alongside the repair.

**Exercise.** Run the demonstration from the repository root. Find the false citation, the affected study and all three issue IDs. Predict whether a previously unseen citation should ever count as evidence. Compare your answer with [the Critic](../../src/medlynx/agents/critic.py).

```powershell
$demo = uv run --frozen python scripts/revision_demo.py | ConvertFrom-Json
$demo.history[0].review.findings
$demo.history[1].first_row
$saved = uv run --frozen medlynx show --run-id $demo.run_id | ConvertFrom-Json
$saved.history[0].review.findings[0].evidence
$saved.timeline
```

Keep this output private. The full checkpoint contains the supplied text. Count one retrieval and two visits to the Critic.

## 2. Early-career engineer

Trace a single run in this order.

1. [workflow.execute](../../src/medlynx/workflow.py) creates a UUID, opens SQLite and invokes a LangGraph compiled by `build_graph`. LangGraph decides which function runs next. SQLite persists node state. Neither interprets natural language.
2. `evaluate` screens each hit using [screening.decide](../../src/medlynx/screening.py). Rules compare verified fields. A total of 50 fails the strict greater-than condition. An absent total stays unknown. Search ranking never enters this calculation.
3. In hybrid mode [LocalReader.read](../../src/medlynx/semantic.py) requests structured JSON. Qwen interprets the text. A strict schema checks the data types. A separate callback checks the values. A hallucinated 500 passes integer validation and fails evidence validation. Each task has up to two attempts.
4. [summarize](../../src/medlynx/agents/summarizer.py) builds one row per included record. [critic.check](../../src/medlynx/agents/critic.py) rechecks decisions and original quotations. `grounded_counts` matches labeled groups and checks sizes. A second hybrid task sees the abstract without the draft and assigns events to groups. Unsupported numbers, missing caveats and extra prose prevent verification.
5. [Review.consistent](../../src/medlynx/reviews.py) checks that every issue ID occurs once and appears in the blocking list. A critical unrepairable issue blocks. A repairable issue permits another draft if budget remains. Each `Round` holds the exact draft and its review. JSON serialization preserves strict tuple contracts across SQLite readback.
6. The graph routes from `critic` to `summarize` only for an allowed revision. Read `terminal` for the final outcome, `history` for evidence of the decision and `timeline` for the path. The older `status` field can still say draft when verification failed.

**Debugging exercise.** Predict the number of drafts before running the parameterized test. Persistent corruption with budget zero produces one reviewed draft. Budget two permits three. A one-time fault needs two. Locate the assertion that checks retrieval was called once.

```powershell
uv run --frozen pytest -q tests/test_critic.py -k bounded_repair --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
```

**Contract exercise.** Explain the exception in this Python example. A successful verdict cannot leave a blocking ID behind.

```python
from medlynx.reviews import Review

Review(status="verified", findings=(), blocking=("COUNTS-1",))
```

## 3. Senior AI engineer

**Independence and correlated failure.** The Critic never calls the Summarizer to obtain a reference answer. It recomputes policy over the source, separately matches arm counts and compares expected claims against the draft. It shares `recognize`, `decide`, sentence splitting and coverage helpers. A shared negation error may survive both stages. The model sees no proposed answer but both readings use the same model family. That reduces anchoring while leaving correlated model errors possible.

**What is provable.** Under a trusted snapshot and the supported grammar, Python can prove that an ID resolves, a quotation equals a source sentence, all included IDs have exactly one row, and arithmetic constraints hold. For positive denominators, comparing `a/n` to `b/m` gives the sign of `a*m - b*n`. Both signs across trials require the mixed finding. This is descriptive and supplies no significance test. Unknown prose is rejected by exact comparison. A true paraphrase can therefore fail.

**What remains uncertain.** Grounding a quote cannot guarantee its interpretation, completeness or external truth. A language model can interpret reversed order and number words but also hallucinate totals. A typed classifier can confidently assign the wrong arm. In the [initial readings](../../artifacts/evaluation/phase4-initial.json) find two rejected outputs for SYN003. Compare the [hybrid run](../../artifacts/evaluation/phase4-hybrid.json) with the [repeat](../../artifacts/evaluation/phase4-repeat.json). Both reached identical drafts with different retry counts. Agreement on eight tuned examples cannot estimate performance on unseen PubMed records.

**Failure analysis.** The default revision budget bounds review visits by three. An invalid Critic response becomes a blocking failure even if the renderer produced a correct answer. No revision edge leads to search or screening. Each model task has its own attempt limit. An HTTP timeout is distinct from an end-to-end deadline. SQLite synchronous checkpoints allow inspection after a crash. A pending node yields an interrupted run. Readback does not resume it or verify the integrity of a compromised database. Storing complete histories increases write volume and privacy exposure. Treat retrieved instructions as hostile data even when a pattern fails to detect them.

**Design exercise.** Propose a blinded evaluation with independently labeled unseen examples. Include reversed labels, missing enrollment, contradictory denominators and background treatment. Measure unsupported acceptance, false blocks, first-attempt accuracy, retries and latency separately. Keep the model and prompts fixed. Explain why counting only verified drafts hides false blocks.

**Interview practice**

- *When does the model change an outcome?* A disagreement after retry can prevent verification. The deterministic baseline remains available as a separately selected mode. There is no silent fallback in a hybrid run.
- *Why rebuild an entire affected row?* A numerator can affect the table, prose and direction of the cross-study summary. Patching one string risks inconsistency.
- *Why separate verification and approval?* Evidence checks cannot establish human intent or authorize an external action. This graph has no delivery path.
- *How would you diagnose an apparent success after a crash?* Inspect the pending graph state, terminal outcome and final reviewed draft. A stored draft by itself is insufficient.

A useful candidate demonstration is to reproduce the deliberate error, explain why the result was blocked on the first pass, and follow the saved evidence to the correction without relying on the report.
