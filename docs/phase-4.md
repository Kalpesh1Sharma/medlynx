# Phase 4 acceptance report

**Awaiting candidate review · 20 December 2026.** The conditional Phase 3 checkpoint is local commit `14c8d1d`. The Phase 4 work remains uncommitted. Neither original assessment file changed. No remote, push, hosted inference, external tracing, approval or delivery was involved.

## What ran

The [workflow](architecture.md) validates scope, retrieves one source, screens each record and renders only included rows. The Critic checks the original retrieval snapshot, screening policy, witnesses and draft. In hybrid mode a local generative model also reads design and enrollment and independently interprets the comparison. Python enforces the evidence requirements. The model receives no proposed answer, issue IDs or verdict. Its disagreement can stop a run. It cannot add an unsupported study or change the threshold. Generation of the final prose remains deterministic.

| Fictional source | Rules and both hybrid runs | Checked evidence |
| --- | --- | --- |
| SYN001 | Include | 240 enrolled. Metformin 12/120 versus placebo 20/120 |
| SYN002 | Include | 320 enrolled. Metformin 24/160 versus placebo 16/160 |
| SYN003 | Needs Review | No reported total |
| SYN004 | Exclude | Publication year 2014 |
| SYN005 | Exclude | Non-human study |
| SYN006 | Exclude | Exactly 50 participants |
| SYN007 | Exclude | Observational design |
| SYN008 | Include | 160 enrolled. Metformin 6/80 versus placebo 7/80 |

The included event proportions go in opposite directions. The drafts retain that conflict and the lack of confidence intervals and p-values in the cited abstracts. These fictional results establish no clinical benefit or harm.

**Regression and measured inference.** All 132 tests passed including 91 retained tests. The separate real local Qwen runs took 25.283 and 19.747 seconds with 13 and 11 chat attempts. Rules took 9.498 seconds. [Evaluation](evaluation.md) records preflight failures, prompt revisions, resources, per-call artifacts and simulated faults. The eight final decisions matched the prior oracle. The first compact probe invented an enrollment figure and failed to interpret one comparison. Neither error was accepted.

## Corruption demonstration

Run `uv run --frozen python scripts/revision_demo.py`. The script changes both the first row and the corresponding prose and adds a fabricated reference and claim. Only the input fault is simulated. The graph runs real local retrieval, screening, rendering, criticism and persistence. See the [reduced report](../artifacts/evaluation/phase4-revision.json). Full witnesses stay in SQLite.

| Review | Excerpt | Verdict and action |
| --- | --- | --- |
| 0 | “[SYN001] Events with metformin: 21/120 versus 20/120 with placebo.” and “[BOGUS] Benefit is proven.” | `revise` with `COUNTS-1`, `CITATION-2` and `CLINICAL-3`. All three are major, blocking and repairable |
| 1 | “[SYN001] Events with metformin: 12/120 versus 20/120 with placebo.” | `verified` with no findings. The unsupported attribution and claim are gone |

The row and prose originally agreed with each other. Checking the original labeled events exposed the wrong numerator. The Summarizer rebuilt the draft from unchanged evidence. One search, eight screens and two reviews were recorded. SQLite readback matched, and a repeat reproduced the same decisions and review history. Permanent corruption stops after the initial draft and two revisions. A verifier failure, evidence mismatch or injection blocks the run. A valid empty or partial result cannot become a verified draft.

## Changed files

| Files | Responsibility |
| --- | --- |
| [agents/critic.py](../src/medlynx/agents/critic.py), [reviews.py](../src/medlynx/reviews.py) | Source checks, constrained claim verification, typed findings, verdicts and revision rounds |
| [agents/summarizer.py](../src/medlynx/agents/summarizer.py), [workflow.py](../src/medlynx/workflow.py), [cli.py](../src/medlynx/cli.py) | Retrieval caveats, graph routing, persistence, inspection, hybrid mode and terminal exit codes |
| [provider.py](../src/medlynx/provider.py), [semantic.py](../src/medlynx/semantic.py) | Local chat, schema validation, task budgets and measured readings |
| [test_critic.py](../tests/test_critic.py), [test_semantic.py](../tests/test_semantic.py) | Adversarial drafts, provenance, checkpoint history, bounded repair and simulated faults |
| [local_preflight.py](../scripts/local_preflight.py), [revision_demo.py](../scripts/revision_demo.py) | Reproducible invented examples and deliberate corruption |
| [README](../README.md), [architecture](architecture.md), [evaluation](evaluation.md), [six reduced reports](../artifacts/evaluation/), [traceability](requirements-traceability.md), [security](security-and-privacy.md), [learning](learning/phase-4.md), [disclosure](ai-assistance.md), this report | Setup, observations, teaching and review evidence |

## Boundaries and decision

Verification is narrow. The Critic has separate row and claim logic but shares extraction patterns, policy and retrieval caveat construction with upstream code. Matching patterns can miss negation or ambiguity. Controlled sentences reject valid paraphrases. Hybrid comparison review requires supported counts for both arms and can block a usable abstract. A small development set, prompt tuning on the same data and run-to-run variability preclude a general accuracy claim. There is no live PubMed hybrid evaluation, clinical validation or automatic recovery from interrupted processes. No additional dependency is required for rules mode.

Recommended local checkpoint after candidate review is `feat(verification): check cited drafts against source evidence and bound LangGraph revisions`. Phase 5 has not started.
