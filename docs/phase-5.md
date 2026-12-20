# Phase 5 acceptance report

**Accepted by the candidate.** The genuine hybrid self-delivery succeeded. The candidate manually reopened an existing checkpoint after losing terminal scrollback, inspected version 1 and approved the full payload digest. The local review, checkpoint and independent ledger agree on the approval and delivery identifiers and approved digest. The verified workflow used 12 local Qwen attempts. Manual reopening demonstrates persistence. It does not demonstrate automatic crash recovery.

Gmail acceptance was recorded at 2026-12-20 04:42:29.775230 UTC with a provider identifier and no error. The candidate personally observed inbox receipt and confirmed that the delivered content matched the preview. No automated mailbox check occurred. The [later reconciliation](../artifacts/evaluation/phase8-audit.json) was verified at 06:38:58 UTC. Do not send again.

## Candidate decision path

Follow [private setup and recovery](gmail.md). The `--review` option preserves existing analysis-only runs while allowing a complete Critic-verified result to pause in LangGraph. The interactive review prints the source, version, recipient, subject, exact message, limitations and cited table. Only an explicit approval bound to the displayed digest can trigger a real send. Rejection stops. Missing or invalid input leaves the review pending. Two requested changes are permitted. Each returns through composition and verification. Changing the source or public search bound also retrieves again.

The [measured restart](../artifacts/evaluation/phase5-interrupt.json) used a test-only address in an isolated local database. Local Qwen processed all eight fictional studies. Separate interpreters requested a detail change and then rejected the new version. Both human choices were simulated. Saved history contained both versions and no delivery reservation. [Evaluation](evaluation.md) records 182 passing tests and fault outcomes.

## Changed files

| Area | Files |
| --- | --- |
| Snapshot, content integrity and self-address validation | [approval.py](../src/medlynx/approval.py) |
| Human interrupt, resume, change budgets, dispatch and interactive commands | [workflow.py](../src/medlynx/workflow.py), [cli.py](../src/medlynx/cli.py) |
| Desktop OAuth, MIME and single-attempt Gmail transport | [gmail.py](../src/medlynx/gmail.py) |
| Separate decision journal, reservation, result and manual reconciliation | [ledger.py](../src/medlynx/ledger.py) |
| Failure injection and regression | [test_approval.py](../tests/test_approval.py), [test_gmail.py](../tests/test_gmail.py) |
| Dependencies and privacy | [pyproject.toml](../pyproject.toml), [uv.lock](../uv.lock), [.env.example](../.env.example), [.gitignore](../.gitignore) |
| Setup, design and evidence | [README](../README.md), [architecture](architecture.md), [security review](security-and-privacy.md), [traceability](requirements-traceability.md), [disclosure](ai-assistance.md), [three-level learning guide](learning/phase-5.md), the runbook, evaluation, restart record and this report |

## Delivery guarantee and limitations

The journal is separate from LangGraph checkpoints. A single conditional approval decision, unique run and approval keys, a committed reservation and a single-use Gmail claim constrain this application to at most one submission attempt per approved run with intact trusted storage. Even zero attempts are possible after a crash. A lost provider response leaves an ambiguous result. A reserved or unknown delivery never automatically retries. Reconcile through Gmail Sent manually. A Gmail ID establishes provider acceptance only. The receipt field requires a separate personal observation.

The candidate configured Google desktop OAuth and the self address after the automated tests. The local CLI assumes a trusted single user. Send-only consent cannot independently verify mailbox ownership. SHA-256 detects content changes against a trusted digest. It cannot authenticate the reviewer. Local files are private but unencrypted by the app.

The existing Critic shares recognition patterns and policy with screening. Controlled wording rejects some valid paraphrases. The evidence set was used during prompt refinement and unseen-data accuracy is unknown. Human changes are constrained to verified detail levels and supported search scope. Broader clinical questions and arbitrary user-written prose are outside this implementation.

Local checkpoint message is `feat(delivery): bind human review to verified reports and reserve Gmail sends durably`.
