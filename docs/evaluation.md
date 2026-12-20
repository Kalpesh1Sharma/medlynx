# Medlynx verification

## Phase 8 final audit

[Three cited answers](answers.md) separate the fictional case audit from the five-record PubMed sample. Both frozen datasets passed their hash checks. Recomputing aggregate statistics from all four stored development and held-out reports reproduced every metric. The [current audit](../artifacts/evaluation/phase8-audit.json) preserves the measured values separately from clean workflow checks. No held-out labels, thresholds or recognition rules were adjusted to address held-out errors.

The original SYN002 row retained the missing confidence interval and baseline risk caveats but dropped a plural statement limiting causal interpretation. Both renderer and checker matched singular phrasing only. The new plural check restores the source sentence. The [new identifier substitution test](../tests/test_acceptance.py) also forces omission of that passage and requires a Critic finding. Historical drafts, approved payload digests and reports were left intact. See [candidate annotation worksheet](annotation-review.md) and [technical failure interview narrative](walkthrough.md#the-failure-to-defend).

## Phase 7 · interface verification

The [workstation](phase-7.md) rendered all eight original records in real rules and hybrid runs. Both produced three inclusions, four exclusions and one unresolved study. The hybrid run recorded 12 calls including one retry. The controlled revision changed the first draft and the actual Critic required one repair. A separate live PubMed rules run through Streamlit AppTest returned 51 matches, screened three and found two exclusions and one unresolved case. These UI integration checks do not extend the held-out benchmark. No additional email or trace was published.

The evaluation screen reads the existing Phase 6 JSON. Study classification, terminal state, field-level agreement and elapsed time remain distinct. The two recorded held-out errors are retained. The [new tests](../tests/test_workstation.py) use temporary state, controlled retrieval and simulated delivery. Chrome and live AppTest checks are described separately in the acceptance report.

## Phase 6 · 20 December 2026

**Local evaluation and both AWS US LangSmith traces verified.** [Reproduction commands](../README.md#reproduce-the-evaluation) write new results under the ignored runtime directory. Measurements are single runs on this machine, not latency guarantees. All model readings used the existing local Qwen2.5 3B Q4_K_M model. No model, prompt, ranking or unrelated score determines the policy thresholds.

### Supplied assessment examples

The [new rules run](../artifacts/evaluation/phase6-original.json) exercised MiniLM, Qdrant, all four agents and SQLite. All eight verdicts agreed with the PDF. The exact fractions below compare metformin with placebo. The abstracts give no confidence intervals or p-values. The findings are mixed, follow-up differs, and the summaries do not establish benefit or harm. No pooling was performed.

| Fictional ID | Decision | Source support and findings |
| --- | --- | --- |
| SYN001 | Include | 2019, randomized 240 adults. 12/120 versus 20/120 over 18 months |
| SYN002 | Include | 2022, randomized 320 adults. 24/160 versus 16/160 over 18 months |
| SYN003 | Needs Review | No reported enrollment total. Avoid inferring it from the design |
| SYN004 | Exclude | 2014 precedes the publication window |
| SYN005 | Exclude | Mouse experiment, no human participants |
| SYN006 | Exclude | Exactly 50 enrolled. The threshold is strictly greater |
| SYN007 | Exclude | Observational cohort with clinician-selected treatment |
| SYN008 | Include | 2020, randomized 160 adults. 6/80 versus 7/80 over 12 months |

The separate [real approved hybrid checkpoint](../artifacts/evaluation/phase6-delivery.json) had the same labels. The candidate manually reopened the saved thread after losing scrollback, then approved the exact version. See [Phase 5](phase-5.md) for the acceptance, receipt and recovery distinctions. No message was repeated.

### Independent fictional evaluation

[Development](../evaluation/development.json) contains 10 records and [held-out](../evaluation/heldout.json) contains 22. Both files and reference annotations were frozen with content hashes before scoring. [Method and review cases](../evaluation/README.md) define sentence references, ambiguous fields and review assumptions. Codex wrote both the inputs and labels. Shared phrasing and small samples limit independence.

#### Annotation limitations

The candidate reviewed 11 selected fictional cases with AI assistance. Four annotation limitations are highlighted below. This was not clinical expert validation. Both modes matched the frozen **Needs Review** label in all four highlighted cases. Agreement measures consistency with the reference labels, which can admit other defensible interpretations.

The [current screening rule](../src/medlynx/screening.py) requires one unambiguous reported total to test enrollment above 50. Exact-value extraction asks what total the source reports. Threshold reasoning asks whether the evidence establishes more than 50 participants. Evidence quality describes gaps or conflicts. The eligibility decision applies the full protocol, including how to handle those flags.

- **HOLD13, sentence 2.** The study assigned 55 participants to each arm. One arm alone establishes enrollment above 50. The exact total remains unreported. With the other criteria met, **Include** is defensible under a rule that accepts lower bounds.
- **DEV06, sentences 1 and 3.** The trial enrolled 48 adults per arm and compared metformin with placebo. If the comparison used at least two non-overlapping groups, enrollment was at least 96. The comparison alone does not establish distinct groups or an exact total.
- **HOLD14, sentences 1 and 5.** The reported totals of 120 and 128 both exceed 50. The threshold holds under either account. The conflict still warrants a flag and may require review before reporting a total.
- **HOLD17, sentence 4.** The only outcome described is an unspecified vascular biomarker. The assessment does not specify whether surrogate cardiovascular endpoints qualify. Even if a protocol accepts some surrogates, the record may lack enough detail to establish that this marker qualifies.

**Future work.** Record a supported lower bound separately from the exact total and cite the evidence for any assumption about distinct participants. Track threshold status separately from quality flags such as conflicting totals or an unspecified endpoint. Define acceptable surrogates and which flags require review before scoring a new benchmark version. Keep v1 annotations and metrics unchanged. Cases that inform a rule change cannot serve as unseen tests of that change.

#### Scoring and results

Each observation is a separate full analysis graph with the original search replaced by a single-record fixture. This isolates classification failures and excludes embedding costs. The independent scorer receives the labels after execution. Original RAG, grouped synthesis and live retrieval have separate runs. Published artifacts report their Git base, configuration and timestamps. Post-sample public parsing changes were checked against all 32 saved observation sets with no differences. No held-out errors were used to tune the model or to select a new threshold.

| Set and mode | Correct | Macro F1 | Sum of workflow time | Model time | Attempts / retries | Verified / no eligible / blocked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Development rules](../artifacts/evaluation/phase6-development-rules.json) | 10/10 | 1.0000 | 292 ms | 0 | 0 / 0 | 2 / 7 / 1 |
| [Development hybrid](../artifacts/evaluation/phase6-development-hybrid.json) | 10/10 | 1.0000 | 13,032 ms | 12,129 ms | 16 / 5 | 2 / 5 / 3 |
| [Held-out rules](../artifacts/evaluation/phase6-heldout-rules.json) | 20/22 | 0.9084 | 910 ms | 0 | 0 / 0 | 5 / 17 / 0 |
| [Held-out hybrid](../artifacts/evaluation/phase6-heldout-hybrid.json) | 20/22 | 0.9084 | 25,255 ms | 23,678 ms | 34 / 8 | 4 / 13 / 5 |

**Confusion matrices.** Each row is the reference class. Prediction columns follow Include, Exclude, Needs Review. The two modes produced identical matrices on each split.

| Reference | Development rules | Development hybrid | Held-out rules | Held-out hybrid |
| --- | --- | --- | --- | --- |
| Include | 2, 0, 0 | 2, 0, 0 | 5, 0, 1 | 5, 0, 1 |
| Exclude | 0, 5, 0 | 0, 5, 0 | 0, 8, 0 | 0, 8, 0 |
| Needs Review | 0, 0, 3 | 0, 0, 3 | 0, 1, 7 | 0, 1, 7 |

| Held-out class, both modes | Support | Predicted | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Include | 6 | 5 | 5/5 | 5/6 | 0.9091 |
| Exclude | 8 | 9 | 8/9 | 8/8 | 0.9412 |
| Needs Review | 8 | 8 | 7/8 | 7/8 | 0.8750 |

All three development classes scored 1.0 precision, recall and F1 on supports 2, 5 and 3. With Include positive, held-out TP=5, TN=16, FP=0 and FN=1. The miss became Needs Review. No ineligible study was included. One indeterminate study was prematurely excluded. Zero observed false inclusions in 16 negatives is insufficient to infer a zero failure rate. Undefined denominators yield JSON null. Macro F1 is omitted numerically if any class F1 is undefined.

**Extraction and evidence.** Both modes retain the same rule observations. Across development, all 80 field values and 82 emitted witnesses matched annotations. One missing field was left missing. In held-out data, human, type 2, enrollment, intervention, cardiovascular outcome and year each matched 22/22. Adult and randomized each matched 21/22. Overall 174/176 field sets matched. One unsupported field filled one of nine expected gaps. Exact witness agreement was 171/174 emitted observations. The numerator counts annotated sentence/value matches. It does not measure recall of all possible evidence. Two misses were additional legitimate adult/human sentences in HOLD01 absent from the frozen witness list. The third was HOLD07. Do not adjust the reference scores retrospectively.

**Draft checks.** Proposed rows matched reference citation, enrollment, available fractions and in-text ID in 2/2 development and 5/5 held-out proposals per mode. Four held-out proposals had full fractions. The fifth preserved unresolved counts. This limited check excludes omitted eligible studies and does not assess arbitrary natural-language factuality. HOLD15 reached verified in rules mode but the hybrid semantic review required both counts and blocked it. Of six reference inclusions, five reached verified in rules mode and four in hybrid.

**Model contribution.** Qwen read 9/10 development records. The remaining instruction-bearing record was blocked before inference. Of 16 development attempts, seven disagreed with validation. All 22 held-out records reached inference. Of 34 attempts, 12 were unsupported by the runtime, including eight corrective attempts in the overall 34. No schema or timeout failures were observed in either set. Against the held-out annotations, 10/34 parsed readings differed in design, total or comparison. This is per attempt, with retries correlated. The runtime rejected two genuinely useful lottery readings. Reading accuracy and application accuracy answer different questions.

- HOLD07 mixed adults and children without a separate adult subgroup. The reference abstains. The rules marked the cohort pediatric and excluded it.
- HOLD20 described allocation by lottery. The reference counts this as random. Qwen returned randomized and 150 twice, but the rule recognizer lacked an explicit witness for that phrasing. The hybrid result stayed Needs Review and was blocked.
- HOLD13 gave only per-arm sizes. Qwen inferred 110 twice. HOLD14 produced 128 despite conflicting totals. HOLD19 was masked without evidence of randomization, but Qwen chose randomized twice. These cases and HOLD15 and HOLD20 account for five hybrid blocks.

Hybrid execution provided an independent interpretation and disagreement signal. It did not improve class accuracy. It increased latency and reduced the number of verified drafts. Stringent corroboration can suppress a useful reading as well as hallucinations.

### Live answer and investigated improvement

Question 3 asks which recent PubMed trials investigate metformin and cardiovascular outcomes in adults with type 2 diabetes. The request used relevance order and a rolling five-year publication window ending at the UTC search date, 20 December 2026.

```text
(metformin[tiab] AND cardiovascular[tiab] AND type 2 diabetes[tiab] AND randomized controlled trial[pt]) AND ("2021/12/20"[dp] : "2026/12/20"[dp])
```

The [final live sample](../artifacts/evaluation/phase6-pubmed.json) had 51 matches, five requested, five fetched and zero missing abstracts at 04:55:55 UTC. Retrieval took 2,671.81 ms, five Qwen attempts took 28,452 ms and the graph took 31,279 ms. No retries, model failures or eligible studies. Re-fetching these five PMIDs with a separate ID query matched all five titles, dates, canonical URLs and abstract texts. Full titles, recorded metadata and witness offsets are in the artifact. Abstracts remain in local SQLite. The observations below come from direct inspection of the returned abstracts.

| PubMed record and date | Decision | What the source supports |
| --- | --- | --- |
| [ATOMIC combination vs monotherapy, July 2024](https://pubmed.ncbi.nlm.nih.gov/38763510/) | Needs Review | Adults, randomized total 185. The primary measures were HbA1c and LDL-C. Cardiovascular risk language does not establish a clinical event endpoint |
| [SURPASS-4 kidney analysis, November 2022](https://pubmed.ncbi.nlm.nih.gov/36152639/) | Exclude | 3,045 screened, 2,002 assigned, 1,995 dosed. Tirzepatide versus insulin glargine was randomized. Metformin was an allowed existing medication |
| [GRADE microvascular and cardiovascular outcomes, September 2022](https://pubmed.ncbi.nlm.nih.gov/36129997/) | Exclude | Four other drugs were assigned on top of metformin. The report discusses 5,047 followed participants. The parser leaves total enrollment and adult status unresolved here |
| [SMARTEST baseline and blinded interim analysis, February 2026](https://pubmed.ncbi.nlm.nih.gov/41311237/) | Needs Review | 2,072 entered randomized treatment. Manual inspection identifies dapagliflozin versus metformin despite a missed rule witness. A mean age of 61.2 cannot establish adult-only enrollment. Interim events are blinded, so no arm comparison follows |
| [ACHIEVE-4 cardiovascular safety, October 2026](https://pubmed.ncbi.nlm.nih.gov/42815506/) | Exclude | 2,749 assigned to orforglipron versus insulin glargine. Metformin is in the preceding medication list. The cardiovascular endpoint does not make it the intervention |

The sample is bounded and non-systematic. The PDF permits zero eligible studies. No further search was selected to obtain a positive answer. These are abstract-level screening decisions with documented uncertainty. No treatment recommendation follows.

**Failure and repair.** The [initial real run](../artifacts/evaluation/phase6-pubmed-initial.json) fetched five records but attempted only one model call. Four abstracts exceeded 2,200 UTF-8 bytes. The Critic blocked verification. The initial list contained [the GRADE cardiovascular analysis](https://pubmed.ncbi.nlm.nih.gov/38344820/) instead of SMARTEST. It describes other agents added to baseline metformin. ACHIEVE-4 also exposed a mistaken treatment role and missed total. Proximity of a drug to the allocation verb let prior medication masquerade as an assigned arm.

The solution preserves the entire abstract up to 4,096 bytes for public inputs with a bounded 4,608-token context. Truncation might lose the enrollment or treatment sentence. Chunking would need additional reconciliation and calls. The extractor now locates the allocation clause separately from prior medication lists, recognizes additions to baseline therapy and handles an explicit participant count preceding random assignment. It does not use IDs. The smaller original synthetic budget remains. The [same-five replay](../artifacts/evaluation/phase6-pubmed-replay.json) used all five real local readings, accepted all five and finished with four exclusions and one review. This isolates the change from relevance drift. Live sample changes are development evidence. The input limit can still block longer articles and one grammatical form of active comparator was missed.

### Critic development experiment

[Before](../artifacts/evaluation/phase6-critic-before.json) and [after](../artifacts/evaluation/phase6-critic-after.json) use the same development sources and isolated draft defects. Before the fix, DEV03, DEV04 and DEV05 were false inclusions verified by both agents. Shared recognition misread never-randomized design, common therapy in both groups and explicit denial of an endpoint. Repeating eligibility with the same recognizer reproduced the mistakes.

The extractor now handles those constructions. The Critic independently scans original text with a token window for contrary evidence. Tests also inject the old positive polarity to exercise this veto separately. A fixed wording normalization admits two measured paraphrases without changing citation, number, arm or qualification checks. A second prompt alone would share the same small model and cost another call. Open paraphrase similarity would not protect swapped digits.

| Development measure | Before | After |
| --- | ---: | ---: |
| Correct decisions | 7/10 | 10/10 |
| Verified incorrect inclusions | 3/10 cases | 0/10 cases |
| Detected faults | 13/16 | 16/16 |
| Missed faults | 3/16 | 0/16 |
| Valid controls incorrectly rejected | 2/3 | 0/3 |
| One-time corrupted draft corrected | 1/1 | 1/1 |
| Persistent corruption stopped after three reviews | 1/1 | 1/1 |

Use `uv run --frozen python -m evaluation critic` and inspect `checks` and `loops`. [Regression tests](../tests/test_phase6.py) cover all three negations and strict numerical mutation. The panel walkthrough should emphasize the three correlated false inclusions. This is a direct example of two components agreeing on the same wrong inference. Both components still use shared recognition, sentence splitting, policy, coverage helpers and, in hybrid mode, Qwen. The token veto covers only selected local contexts. No independence or general semantic accuracy guarantee follows.

### Reliability and trace evidence

The [scenario table](reliability.md) distinguishes [239 passing tests](../artifacts/evaluation/phase6-reliability.json) from the [live AWS US readback](../artifacts/evaluation/phase6-external.json). All 206 previous cases retained their passing results. The 33 new cases use mock HTTP to check both regions, credential handling, redirects, delayed reads and refusal isolation.

Final [v2 readback](observability.md) rechecked both historical roots and all children without new writes. The original GCP US endpoint returned 403. The unchanged file key worked against the AWS US endpoint. The hybrid run completed in 8,841 ms with four local Ollama calls and no Critic findings. The 71 ms rules run deliberately introduced one unsupported claim. The first Critic blocked it and the second accepted the corrected draft. A transient 404 on the revision cleared without a second upload. Authenticated GETs confirmed 12 hybrid and 10 rules spans, including their parent relationships and completion. Durations measure local execution and exclude publication. See the [private review procedure and trace IDs](observability.md).

## Phase 5 · 20 December 2026

Windows, CPython 3.12, frozen dependencies and fresh workspace test directories. The README checks ran with offline dependency resolution, `--tb=line` and user warnings elevated to errors. The final offline suite passed **180 with 2 opt-in skips in 10.38 s**. Enabling both real MiniLM and public PubMed checks passed **182 in 22.15 s**. This includes 132 unchanged earlier cases plus 50 new cases. Gmail used controlled doubles only. Lock consistency, installed dependency compatibility, Ruff lint and formatting were checked separately.

| Scenario | Execution | Observation |
| --- | --- | --- |
| [Hybrid interrupt and restart](../artifacts/evaluation/phase5-interrupt.json) | Real local MiniLM, Qwen, LangGraph and SQLite. Simulated human choices in separate Python processes | Eight screens, one retrieval, 12 model attempts through version 1 and 15 cumulatively through version 2. Two verified previews. Both saved versions matched on reopening. Final rejection with zero reservations and zero Gmail calls |
| [Human gate](../tests/test_approval.py) | Invented 84-person study. Empty and invalid input, rejection, stale IDs, different self address, changed content and recomputed hash | No unapproved delivery. Explicit simulated approval persisted. New scope replaced active evidence and an empty or failed source could not retain the prior draft |
| Bounded changes | Simulated content change, scope change and third request | New checks and versions, then human revision exhaustion. No delivery |
| Races and replay | Two concurrent workflow approvals and six competing ledger dispatch calls | One winning decision and one simulated attempt per case. A separate SQLite writer acquired the lock during the simulated call. Reconciliation could not consume an active dispatch |
| Process loss | Injected SystemExit after reservation and after simulated acceptance before the completion write | Both left a reservation. Reopening the ledger and replaying made no further attempts. Checking Sent and recording absence kept an unknown outcome |
| [OAuth and message boundaries](../tests/test_gmail.py) | Real OAuth URL generation with fake client data, simulated consent, refresh, revoked grant and HTTP transport | Send-only scope and PKCE checked. Invalid client endpoints rejected. Decoded MIME matched the preview. No CC or BCC. No response body leaked |
| Response handling | Controlled 200, 400/401/403/429, redirect, 503, timeout and malformed success | One request each. Success with ID recorded as accepted. Explicit refusals failed. Ambiguous outcomes stayed unknown. Replaying directly at the Gmail adapter also failed closed |

The initial private-file experiment encountered a Windows sandbox ACL restriction during temporary-file creation. Private writes now create one exclusive randomly named file and replace the destination atomically. Tests ran with a writable local Windows test directory. A later review found that an empty or failed scope change could retain an intermediate routing label. Fetch now records the actual result and both cases have regression tests.

**Subsequent live demonstration.** The candidate configured desktop OAuth, recovered the hybrid run manually after losing scrollback, reviewed the payload and approved version 1. Local inspection matched the checkpoint to the independent reservation at 04:42:28.358511 UTC, dispatch start at 04:42:28.364409 and acceptance at 04:42:29.775230 on 20 December 2026. The ledger holds a provider identifier with no error. The candidate confirmed inbox receipt and matching content personally. The candidate later reconciled receipt at 06:38:58 UTC, verified against the local ledger. There was no automated mailbox read, automatic crash recovery or repeated send. See [acceptance](phase-5.md).

## Phase 4 · 20 December 2026

Read the [acceptance report](phase-4.md) alongside the sanitized evidence below. The full original inputs and checkpoints remain local. A call means a generated response attempt, including rejected attempts. The CLI timings include retrieval and orchestration. Model time sums individual chat wall times. The measurements are separate runs with different cache state.

| Run | CLI time | Qwen calls | Chat time | Observed output |
| --- | ---: | ---: | ---: | --- |
| [Rules](../artifacts/evaluation/phase4-rules.json) | 9,498 ms | 0 | — | Verified, eight screened, three cited |
| [Hybrid](../artifacts/evaluation/phase4-hybrid.json) | 25,283 ms | 13 | 11,517 ms | Verified after two corrections. 2,775 input and 279 generated tokens |
| [Hybrid repeat](../artifacts/evaluation/phase4-repeat.json) | 19,747 ms | 11 | 10,465 ms | Verified without retries. 2,343 input and 250 generated tokens |

**Setup and identity.** The installed Ollama 0.40.24 loopback service listed Qwen2.5 3B, GGUF Q4_K_M, 3.1B parameters and 1,929,912,432 bytes on disk. See [digest and limits](security-and-privacy.md). The running model reported 2,081,779,875 bytes in VRAM with a 2,048-token context on a 4 GiB GTX 1650. Available system RAM before and after the first hybrid run was 2,485 and 2,935 MiB, then 2,786 and 2,788 MiB on repeat. These are snapshots. They establish neither peak process usage nor minimum hardware requirements. No model pull or hosted inference occurred.

**Investigation and corrections**

1. On invented inputs, the Phase 3 long extraction requested repeated verbatim sentences. One request timed out at about 60 seconds. Another took 32.31 seconds and used boolean false for missing numeric enrollment and for human despite adult subjects. Strict validation rejected the output. A small boolean probe using a shorter context took about 5.98 seconds cold and 0.50 seconds warm. These exploratory timings are separate from the measured graph runs.
2. Split the generation into two short readings. Keep source quotations in Python. The [initial compact trial](../artifacts/evaluation/phase4-initial.json) made 13 real calls in dataset order outside the graph. Qwen invented 500 for SYN003 twice. For SYN008 it read six and seven correctly but twice returned unclear for the comparison. Both tasks failed validation. The reader instructions now distinguish missing enrollment from reported totals, and a comparison arm from background treatment. The validators still require exact agreement.
3. The [invented preflight](../artifacts/evaluation/phase4-preflight.json) passed all three cases in 1,404, 407 and 904 ms. A [scripted repeat](../scripts/local_preflight.py) passed in 4,747, 407 and 1,409 ms. It recognized 67 enrolled adults, preserved an unknown observational total and correctly mapped 8 versus 4 events even with placebo mentioned first in the result. This last example tests semantic interpretation outside the current renderer grammar. It does not authorize adding an unsupported row.
4. In the first complete graph run, six of eight screening readings agreed on attempt one. SYN007 and SYN005 omitted totals. The retry asked for another reading without supplying the answer. It returned 600 and 80 respectively. All three blinded comparison readings passed on attempt one. Chat attempts ranged from 401 to 1,310 ms. The repeat passed all eleven tasks on attempt one. Both returned null for SYN003. No schema failures in these two graph runs. Fixed seed and zero temperature still produced different retry counts.
5. Compared all decisions and complete drafts against the rules checkpoint, including the corrected demonstration. Verified equality. The first hybrid run also matched the baseline retrieval hits. Separate CLI readback reproduced the reviewed drafts and model logs. The repeat used the final count checks. No gain in screening accuracy demonstrated. Prompt changes used the same eight records, so this is development evidence only. The final model check can withhold verification and cannot establish a new fact by itself.

**Failure cases and regression.** The [corruption replay](../artifacts/evaluation/phase4-revision.json) used the actual rules graph and Critic. The fault was deliberately injected only on the first render. The [tests](../tests/test_critic.py) inject permanent faults as well. The budget of two stops after three failed reviews with `revision_exhausted`. Invalid review contracts and raised exceptions produce `blocked`. Simulated local HTTP and reader responses in [semantic tests](../tests/test_semantic.py) exercise digest mismatch, invalid type, unsupported total and disagreement. They contribute no live inference results.

The README suite with frozen offline dependency resolution, fresh workspace test directories and `-W error::UserWarning` passed 130 tests with two opt-in skips in 3.17 s. With both test flags enabled it passed **132 in 13.47 s**, including all 91 previous tests and 41 new cases. The opt-ins exercise the real CPU MiniLM model and public PubMed retrieval. The Qwen runs above were separate. Ruff lint and format, offline lock check and package compatibility passed. No changes to the original requirements or previous tests.

## Phase 3 · 19 December 2026

| Scenario | Expected | Actual | Result and lesson |
| --- | --- | --- | --- |
| Synthetic graph | Screen all eight and cite only eligible trials | 3 included, 4 excluded, 1 review. All six event fractions and durations matched. 15,315 ms for captured CLI run | Pass. [Run metadata](../artifacts/evaluation/phase3-synthetic.json). Record ranking did not decide inclusion |
| Live graph | Screen only the requested recent PubMed sample | 51 matches, 3 fetched, all initially unresolved, 4,096 ms | Retrieval and routing passed. [Initial run](../artifacts/evaluation/phase3-pubmed.json). Manual inspection identified extraction gaps |
| Fixed live-record replay | Recognize written totals and distinguish background therapy from randomized comparison | 185 recognized in PMID 38763510, cardiovascular outcome unresolved. PMIDs 36129997 and 36152639 excluded for comparison mismatch. No eligible studies in this sample | Pass on inspected examples. [Before and after](../artifacts/evaluation/phase3-replay.json). Reused actual SQLite evidence without another search. No claim about remaining matches |
| Edge cases | Reject count mismatches, invalid model JSON, unrelated or invented quotes, injections and improper sources | Controlled tests blocked unsafe inclusion and impossible event counts | Pass. Mock model responses do not establish LLM quality |
| Persistence | Preserve source text, decisions and drafts after CLI restart | Separate show processes matched both captured runs. Typed JSON round trips verified with warnings treated as errors | Pass. Saved state can be inspected without repeating inference |
| Real model readiness | Establish access without sharing restricted data | No Ollama listener, Gemini unauthenticated 403 | Blocked for real generative inference. No live LLM output claimed |

The first direct serialization of strict nested Pydantic models through LangGraph restored tuples as lists and produced serializer warnings. Explicit JSON checkpoint fields plus strict revalidation fixed this. A later regression check found that the new written-number parser also read a per-arm count of 90 as a second total for SYN004. Its exclusion was unchanged, so verdict-only testing missed the error. We added explicit per-arm guards, a 180-total assertion and independent numeric and written examples. Final replay reproduced the complete synthetic observations and draft and the corrected live decisions.

Final commands used the README environment toggles and `uv run --frozen --offline pytest -q --tb=line -W error::UserWarning --basetemp ".medlynx/pytest-$([guid]::NewGuid())"`. Offline execution passed 89 with two opt-in skips in 2.40 s. Full execution passed 91 in 13.55 s including all 33 Phase 2 tests. uv offline mode controls package resolution, not HTTP traffic inside the live test. Ruff checks, lock validation and package compatibility checks passed. Sanitized reports omit full quotations and abstracts, which remain available locally via show.

## Phase 2 verification · 19 December 2026

Tests ran on Windows x64, CPython 3.12.16. The [README](../README.md) contains replay commands. The saved JSON files are CLI reports with each abstract body replaced by its character count. This preserves provenance without duplicating full source text.

| Scenario | Expected | Observed | Result | Evidence and lesson |
| --- | --- | --- | --- | --- |
| Sync and model setup | Locked environment, verified files | 65 installed packages compatible, clean model download verified | Pass | uv sync --frozen --offline, uv pip check --offline and medlynx model in an empty working folder. Package and model integrity are separate checks |
| Coverage | Entire corpus available without truncation | 8/8, 384 dimensions, 58–111 tokens including special tokens out of 256 | Pass | [Index](../artifacts/evaluation/index.json). One point per complete abstract sufficed |
| Query sensitivity | Distinct focused queries change first hit | Rodent query led with SYN005 at 0.51729. Routine-care query led with SYN007 at 0.49623 | Pass | test_real_ranking_and_persistence. Useful smoke checks, insufficient for a general recall estimate |
| Complete search | Return all original IDs | [Eight ranked hits](../artifacts/evaluation/synthetic.json). SYN007 first and SYN008 seventh | Pass | Limiting to three would omit a required fixture |
| Reuse and rebuild | Reopen without re-embedding documents, rebuild on metadata change | Reopened, reproduced ranking and compared scores within tolerance after fresh rebuild. Changed metadata selected another collection | Pass | test_real_ranking_and_persistence. Loading the encoder still takes time |
| API failures | Distinguish empty, partial, transient and permanent outcomes | Zero results skipped fetch. 429, timeout and 503 recovered in simulated cases. Persistent 503 stopped after three calls. Invalid and conflicting IDs failed | Pass | HTTPX MockTransport in test_pubmed.py. Successful search and successful download are independent |
| Live search | Retrieve real metadata, abstracts and stable URLs | [51 matches, 3 fetched](../artifacts/evaluation/pubmed.json), no retries, 2454 ms | Pass | Bounded search only. Neither a publication type nor a mention of a drug establishes eligibility |
| Live fixed identifier | Verify known PMID and DOI | PMID 36129997 matched year, title prefix, URL, abstract presence and DOI | Pass | test_real_pubmed. A stable identifier is a better regression target than relevance position |

Two live searches used the same query and 2021-12-19 through 2026-12-19 publication window. Run 50d1423d-22b6-4b36-b1bb-97e24b953563 at 12:20:54 UTC returned 36129997, 42815506, 36152639. The saved run at 12:24:15 UTC returned 38763510, 36129997, 42815506. Both counts were 51. The ordering difference is observed. Its cause is unknown.

## Investigated failure

The first actual index build stopped at the Qdrant client block with `TypeError: 'QdrantClient' object does not support the context manager protocol`. The installed qdrant-client 1.20.1 exposes close(). SyntheticIndex.build and search now wrap it in contextlib.closing, which calls close even when the operation raises. The first corrected build reported created=True and eight records. A later CLI process reported created=false with the same digest. The real model test now reopens the same directory and checks identical hits.

## Test execution

The default Windows pytest temporary path denied access. A new per-run workspace base directory resolved seven setup errors without changing the tests. Final runs used the README flags and uv offline mode for dependency resolution. Pytest reported 31 passed and 2 intentionally skipped in 1.32 s offline, then 33 passed in 15.21 s including CPU embeddings and real PubMed. Ruff lint and format checks passed. No hosted model, approval, Gmail delivery or trace test was executed.
