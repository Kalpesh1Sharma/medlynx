# Medlynx · final acceptance report

20 December 2026 · Brainbox Engineering Graduate Programme · private candidate review

## 1. Executive decision

The approved Phase 7 workstation was committed locally as `542cede`. The final audit reproduced the offline workflow, verified the original decisions and external evidence, and corrected three narrow issues. The candidate retains final submission authority. No new email, trace publication, public repository or remote push occurred.

| Area | Judgment | Basis |
| --- | --- | --- |
| Engineering implementation | **GO** | All 272 tests passed with both opt-ins, all original examples were checked and the clean browser workflow ran. This judgment covers the assessment prototype only |
| Assessment compliance | **CONDITIONAL GO** | Mandatory technical behaviors have evidence. The personal walkthrough and explanation still have to be delivered |
| Reproducibility | **GO** | Fresh Windows environment and fresh index passed using the owner's original inputs and verified caches. Other OSes and a cold network installation remain unverified |
| Submission package | **CONDITIONAL GO** | Private source ZIP and reduced evidence prepared. Candidate must approve the files, supply recording access and verify the reviewer has the original inputs. Existing Git identity metadata is unsuitable for direct sharing |
| Interview preparation | **CONDITIONAL GO** | Timed walkthrough, technical questions and exercises ready. Independent understanding, annotation review and rehearsal have not been demonstrated |

## 2. Mandatory assessment compliance

The [requirement matrix](acceptance-matrix.md) maps the two-page assignment to code, tests, evidence, demonstration and remaining gaps. The [three answers](answers.md) distinguish fictional results from public literature. The examples explicitly separate synthetic-only questions 1–2 from live question 3. One source per run therefore satisfies the specification. There is no requirement to merge the two sets.

## 3. Optional stretch

The candidate reviewed the Streamlit interface, hybrid execution, study screening, Critic demonstration, evaluation and observability, human review history and exported JSON. The optional Claude Skill plus PubMed connector was **not performed**. The available tool and plugin inventory did not provide an authenticated Claude session, and no local Claude CLI was found. The candidate's account entitlement is unknown. [Candidate instructions](submission.md#optional-claude-work) describe how to check free access, produce the requested evidence and document limitations. No Claude brief, connector screenshot or citation verification is claimed.

## 4. Architecture

[Seven diagrams](system.md) cover agent routing, RAG, bounded verification, persistence, authorized delivery and metadata export. LangGraph routes typed data between four functions. The optional Qwen readings can flag disagreement. Python controls extraction corroboration, thresholds, cited prose, Critic policy and dispatch conditions. The workstation delegates execution to the same backend. Immutable review snapshots and a separate delivery journal preserve the approval boundary.

## 5. Changes during this audit

- Restored the plural causal caveat in SYN002. The previous singular pattern missed it in both drafting and verification. New tests also substitute all source identifiers and force omission of the caveat.
- Hardened OAuth code exchange and refresh with a fixed verified HTTPS destination, explicit timeouts, refusal of redirects and no adapter retry. User-facing OAuth and authorization procedures remain unchanged.
- Eligibility now reads “Completed · 1 for review” when applicable. The report distinguishes passing Critic checks from clinical validation. A corrected draft now says it passed checks, while the failed draft retains its warning. Missing-model instructions identify the model and local check. Source, mode, receipt distinction and horizontally scrollable evidence tables were retained.
- Rewrote the reviewer README, added the [interview guide](learning/phase-8.md), [walkthrough](walkthrough.md), [annotation worksheet](annotation-review.md), [submission checklist and draft](submission.md), review artifacts and release audit. The [AI disclosure](ai-assistance.md) separates candidate actions from assistance. No new application dependency or assessment fixture change.

## 6. Executed tests

[Machine-readable audit](../artifacts/evaluation/phase8-audit.json) includes the executed test names and multiplicities. The prior 263 results were matched against the new full inventory. Nine new cases cover renamed identifiers and evidence, OAuth destinations and SDK retry counts, interface labels, defaults and held-out measurements.

| Run | Observed result |
| --- | --- |
| Main Windows workspace, offline | 270 passed, two opt-in skips, 76.69 s |
| Main workspace with real CPU MiniLM and live public PubMed | 272 passed, no skips, 68.81 s |
| Clean Windows workspace, offline | 270 passed, two opt-in skips, 57.99 s |
| Ruff lint, format, dependency compatibility, lock and diff checks | Passed |
| Chrome in clean installation | Loopback listener, eight study rows, three evidence rows, restored causality caveat, corrected stages and Critic labels, actual revision workflow, 390 px keyboard scrolling |

Real PubMed and MiniLM checks were enabled on the full run. Auth failures, timeouts, stale approvals, concurrent dispatch and delivery uncertainty were simulated. The [reliability table](reliability.md) records observed behavior and lessons. The new OAuth guard was not tested with new credentials or a real send. Hybrid measurements are preserved from previous genuine executions.

## 7. Clean installation and browser

A fresh working directory and local empty Git index were populated with the source, lock and owner-supplied files. No private configuration, prior run, database, Qdrant directory, personal Git history or existing virtual environment was copied. Credential and integration variables were cleared for the child process. A new environment was installed with frozen uv resolution using the machine's dependency and Python caches. Nine pinned MiniLM files totaling 91,567,913 bytes were hash-checked before reuse. The normal model command verified them again. No unnecessary model download was made.

Windows, uv 0.13.14, CPython 3.12.16. The clean index reported created, eight records and dimension 384. The rules CLI produced a verified three-row report. The standalone and browser Critic demonstrations each produced revise followed by verified. The saved IDs are in the audit JSON. The clean workspace was kept separate from the candidate database. Executable files and lock were checked byte-for-byte against the final source. Documentation changes do not affect these executions.

Loopback binding was observed at 127.0.0.1:8501. Headless Chrome used external test tooling outside the application environment. Local captures are in ignored `artifacts/private/phase8/` under start, screening, evidence, mobile and critic PNGs. Keyboard scrolling moved the narrow table while the document stayed within 390 pixels. The test server was stopped. Browser testing does not establish screen-reader or cross-browser conformance.

## 8. Security and privacy

[Security audit](security-and-privacy.md) covers account configuration, model endpoints, evidence escaping, path handling and dependency checks. The reachable Git history contained the candidate mailbox in the author or committer identity of all six commits. It was absent from scanned file contents. No exact credential values were found in the scanned commits or project files. No history was rewritten. Do not share the working directory or its Git history. The ZIP excludes Git metadata, runtime state, secrets, owner originals and screenshots. Private reviewer access and a separately authorized recording are still required.

A release-specific PyPI metadata check reported no active listed advisory or yanked release for 115 installed third-party versions at inspection. It used public package coordinates only. No private repository upload occurred. This is a point-in-time check, not a certification. OS controls, the local account, binary provenance beyond available hashes and exhaustive secret detection were outside the verified scope.

## 9. Evaluation integrity

The [evaluation](evaluation.md) retains the four frozen development and held-out reports. Recomputing aggregates matched all stored metrics. Both modes classified 20/22 held-out cases correctly, macro F1 0.9084, Include precision 5/5 and recall 5/6, with 174/176 matching field values. Rules took 910 ms with five verified reports, 17 no-eligible and zero blocked. Hybrid took 25,255 ms with four verified, 13 no-eligible and five blocked. No tuning against held-out failures occurred. The two dataset hashes and original assessment materials were preserved. All eight original decisions matched after replacing IDs.

The [primary investigation](walkthrough.md#the-failure-to-defend) demonstrates the shared recognition failure and split between new independent checks and remaining correlated errors. The improvement from 13/16 to 16/16 detected faults is a development result. The 32 fictional reference cases were AI-authored. Candidate annotation review is pending.

## 10. Genuine external evidence

- [Live search](../artifacts/evaluation/phase6-pubmed.json) recorded five retrieved articles out of 51 matches, including two unresolved and three excluded. The separate live AppTest result sampled three. Neither provides an eligible effect estimate.
- [Gmail](../artifacts/evaluation/phase6-delivery.json) was approved before reservation at 04:42:28.342168 and 04:42:28.358511 UTC respectively. The claim was recorded at 04:42:28.364409, provider acceptance at 04:42:29.775230, and personal receipt reconciliation at 06:38:58.031191. All timestamps are 20 December 2026. The immutable snapshot, reply, approval and delivery rows matched the payload hash, version and identifiers. The configured local grant has the send-only scope. Two read-only reopens agreed. The provider ID matched but is omitted. This is journal evidence plus candidate observation, not an automated mailbox read or a remote MIME retrieval. Uncertainty after a claim precludes automatic retry. The application guarantees at most one claimed attempt per intact run, not exactly-once inbox delivery.
- [LangSmith](observability.md) originally returned 403 on GCP US for an AWS US credential. The allowlisted AWS origin worked without token regeneration. Initial revision readback returned 404 during indexing. Later GETs confirmed every span without replaying writes. The candidate separately reran the demonstration and checked the dashboard. Phase 8 used v2 project, trace and run GETs only. All 12 success and 10 revision spans matched. The [reduced export](../artifacts/evaluation/phase8-traces.json) preserves parent operation, timing, controlled rejection, retries and four token readings. An original controlled failure followed by repair is distinct from a terminal failure. These demos did not approve or send mail.

## 11. Remaining limitations

Small samples, fixed query scope, incomplete English recognition, partial verifier independence, trusted local files and manual recovery limit the result. There is no clinical validation or production claim. First-install networking, macOS and Linux were not tested in a clean environment. Original inputs are intentionally omitted from the review archive. The optional Claude exercise and human presentation remain unverified.

## 12. Candidate actions

Review representative labels, capture sanitized private dashboard evidence before retention expiry, rehearse the panel questions, record and review the walkthrough, check original-material permissions and verify access to the exact intended package. No new Gmail attempt or tracing publication is required.

## 13. Submission

Use the [submission checklist](submission.md). The private review ZIP and its separate checksum are local under `dist/`. Use only after candidate sign-off. Do not send the original repository history. The private reviewer must supply the unchanged owner inputs separately. No email or repository transfer was made.

## 14. Demonstration commands

After [setup](../README.md#run-from-the-repository-root), run from the repository root, one workflow at a time. Stop Streamlit before running the CLI against the same local index.

```powershell
uv run --frozen streamlit run app.py
uv run --frozen medlynx run --source synthetic --mode rules --question "Which synthetic studies qualify under the screening rules?"
uv run --frozen medlynx run --source synthetic --mode hybrid --question "Which synthetic studies qualify under the screening rules?"
uv run --frozen python scripts/revision_demo.py
uv run --frozen medlynx run --source pubmed --pubmed-limit 5 --question "Which recent PubMed trials investigate metformin and cardiovascular outcomes in adults with type 2 diabetes?"
```

Hybrid requires the pinned local model and PubMed requires a network connection. See [fallback sequence](walkthrough.md#backup-and-recording-checklist) and [testing commands](learning/phase-7.md).

## 15. Git status

Branch `main` at `542cede`, approved Phase 7 checkpoint. Phase 8 changes are intentionally unstaged and uncommitted. They comprise the README and documentation, Streamlit labels and service guidance, Summarizer and Critic caveat matching, OAuth token transport, acceptance tests and two reduced JSON reports. No changes to `requirements/`, `evaluation/development.json`, `evaluation/heldout.json`, `pyproject.toml` or `uv.lock`. Private artifacts and the ZIP remain ignored.

## 16. Recommended checkpoint after review

`chore(acceptance): verify assessment evidence and prepare private reviewer handoff`

Review the staged set and author privacy before any future commit. This report grants no submission or publication authorization.
