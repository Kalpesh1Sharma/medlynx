# Phase 7 acceptance report · 20 December 2026

**Approved by the candidate.** The optional workstation sits over the existing CLI backend. Phase 6 is checkpointed locally at `0eadbb6` with subject `feat(evaluation): benchmark hybrid screening and add privacy-safe LangSmith trace export`. Phase 7 was committed locally as `542cede` after candidate review of the workstation, hybrid execution, screening, Critic, evaluation, observability, human review history and JSON export. No repository publication, delivery or new trace publication occurred.

## Launch

From the repository root, after [model and dependency setup](../README.md#run-from-the-repository-root), run the following command.

```powershell
uv run --frozen streamlit run app.py
```

Visit [127.0.0.1:8501](http://127.0.0.1:8501) and stop with Ctrl+C. The verification server was closed after testing.

## Implementation and changed files

| Files | Purpose |
| --- | --- |
| [app.py](../app.py), [.streamlit/config.toml](../.streamlit/config.toml) | Loopback launch, explicit run submission, navigation, session and error handling |
| [Service](../workstation/service.py), [package](../workstation/__init__.py) | Calls the shared workflow, model checks, SQLite history and ledger. Holds a workstation lock during new analyses |
| [Views](../workstation/results.py), [reports](../workstation/reports.py), [primitives](../workstation/ui.py), [styles](../workstation/style.css) | Screening, passage inspection, verified synthesis, review, metrics, trace evidence and local timings |
| [Revision demonstration](../scripts/revision_demo.py) | Extracts a fresh one-use corruption function shared by the script and interface |
| [Project](../pyproject.toml), [lock](../uv.lock) | Streamlit 1.68.0 is the sole new direct dependency. The resolver added 18 packages without replacing the existing backend libraries |
| [Tests](../tests/test_workstation.py), [reduced verification](../artifacts/evaluation/phase7-verification.json) | 22 workstation cases and local execution evidence |
| [README](../README.md), [architecture](architecture.md), [traceability](requirements-traceability.md), [privacy](security-and-privacy.md), [evaluation](evaluation.md), [Phase 6](phase-6.md), [learning guide](learning/phase-7.md), [AI disclosure](ai-assistance.md) | Operating instructions, scope, evidence and limitations |

Streamlit was selected for a synchronous, single-user Python app with native testing. No additional server framework, identity system or database was introduced. Playwright was installed only in ignored local test tooling. Browser inspection used installed Chrome.

## Verified executions

The [machine-readable report](../artifacts/evaluation/phase7-verification.json) records the full workflow IDs. All four checkpoints were reopened. None had a requested review, frozen message or delivery reservation.

| Genuine execution | Outcome |
| --- | --- |
| Chrome, rules, original corpus | Verified. Eight screened, three Include, four Exclude, one Needs Review |
| Chrome, hybrid, original corpus | Verified. Same eight verdicts. Local Qwen made 12 attempts including one retry |
| Chrome, deliberate corruption | Real rules graph and Critic. Revision requested on draft one, verified on draft two |
| AppTest, live PubMed, rules | 51 matches at retrieval, three inspected. Two Exclude and one Needs Review. Terminal `no_eligible`, zero model calls |

All three synthetic runs matched the original per-ID classifications. Chrome showed eight screening rows and three eligible evidence rows. Filtering to Needs Review isolated SYN003. The evidence view showed the original mixed findings and denominators. The historical PubMed checkpoint also opened in Chrome. A clean Critic round on an empty eligible set does not authorize synthesis. The evaluation view uses stored development, held-out, original, public sample and Critic challenge reports. It separates class accuracy from workflow completion.

### Human review and observability

A user can request a frozen snapshot on a new eligible analysis. The browser cannot resume the human interrupt or submit a reply. This deliberate CLI handoff keeps the decision and immediate Gmail attempt inside the existing confirmation path. The review screen reopens the checkpoint, shows the version, Critic outcome and hash, and requires deliberate reveal of recipient, body, subject and frozen evidence. An exact comparison caught a final newline removed by Streamlit's code renderer. The corrected preview passed the full body comparison.

The candidate's real acceptance and subsequent receipt confirmation were inspected privately. Reconciliation was already recorded at 06:38:58 UTC. Gmail access remains send-only. Pending, rejected, reserved, accepted, failed and uncertain outcomes were exercised with isolated state and controlled senders. The UI never reads the mailbox or retries delivery.

[Phase 6 evidence](observability.md) distinguishes the initial regional 403 from a temporary 404 after ingestion. During closure the original 22 spans were read with the supported v2 API. The candidate separately confirmed the dashboard. The workstation shows saved results and timings without credentials or live publication.

## Screenshots and verification

Fourteen actual PNGs are private on the candidate machine under `artifacts/private/phase7/`. The filenames below are local navigation aids. They are excluded from Git. These are Medlynx interface captures. Sanitized screenshots from the LangSmith dashboard are still outstanding.

| View | Private filenames |
| --- | --- |
| Research, rules, hybrid | `research.png`, `screening.png`, `hybrid.png` |
| Screening details and evidence | `needs-review.png`, `evidence.png`, `pubmed.png` |
| Verification and history | `critic.png`, `history.png`, `review.png` |
| Evaluation and telemetry | `evaluation.png`, `observability.png`, `timings.png` |
| Smaller viewport | `mobile.png`, `mobile-results.png` |

Chrome checks covered desktop widths of 1,440 pixels and narrow widths of 390 pixels, keyboard Tab navigation from the question to source, keyboard mode selection, filters, reports, historical runs and private review with the message hidden. The page width stayed within the viewport. Wide tables scroll inside focusable regions. Captions and wrapping were adjusted after visual inspection. Screen readers, other browsers and formal accessibility conformance were not tested.

| Check | Result |
| --- | --- |
| Offline pytest | 261 passed, 2 opt-in skips in 20.93 s |
| CPU MiniLM and public PubMed enabled | 263 passed, zero skips in 50.03 s. Preserved all 239 baseline cases plus two v2 and 22 workstation cases |
| Static checks | Ruff lint and format, uv lock validation, package compatibility and Git whitespace checks passed |
| Assessment integrity | Both supplied files matched their original SHA-256 values. No changes under requirements |

Tests use retrieval doubles for empty, incomplete, timeout and failed paths, model unavailability, simulated delivery and unexpected exceptions. They exercise real SQLite and graph transitions, rerenders, blocked revisions, stale decisions, missing artifacts, malicious markup and restricted exports. Live evidence is listed separately above.

## Limitations and candidate actions

- This is a local, single-user demonstration with a trusted filesystem. Avoid a simultaneous CLI index session. No unattended crash recovery or cross-machine coordination is claimed.
- The progress indicator covers the running job. Stage outcomes appear after completion. Node timings are session-local. Reopened checkpoints retain visits and any saved model calls. The private review decision stays in the CLI.
- The existing scope, reading limits, shared recognition errors, bounded PubMed search and annotation limitations remain. There is no clinical validation.
- Remaining candidate tasks are to inspect representative annotations, capture sanitized LangSmith dashboard evidence and rehearse the assessment walkthrough. Gmail receipt was reconciled. Do not repeat delivery or trace publication.

Local checkpoint `542cede` has subject `feat(ui): add local Streamlit research and evidence review workstation`. See [final audit](phase-8.md) for the subsequent refinements.
