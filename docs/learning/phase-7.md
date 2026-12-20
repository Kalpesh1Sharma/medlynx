# Learning the Medlynx workstation

## 1. Complete beginner

Streamlit turns a Python script into a page in your browser. It suits this project because the research tools already run locally in Python. You can use the same tools in a terminal. The browser presents the results and provides controls for choosing a question, source and mode.

Start in the repository root. Follow [first-time setup](../../README.md#run-from-the-repository-root) if the local model files are missing.

```powershell
uv run --frozen streamlit run app.py
```

Open [the local workspace](http://127.0.0.1:8501). Leave the terminal running. Stop it with Ctrl+C. Do not open a public tunnel or use patient data.

1. Select the fictional corpus and Rules only. Leave private review unchecked. Click **Run analysis** once. Search retrieves evidence, Eligibility applies criteria, the Summarizer builds an included-only report and the Critic checks it. LangGraph coordinates these operations.
2. Choose **Needs Review**. Inspect SYN003 and its missing enrollment. Explain why the total cannot be guessed from a high similarity score. Switch to **Evidence** and identify the three eligible citations. Compare the direction of the event proportions.
3. Open **Critic demo**. Read the controlled warning before running it. Compare the rejected count with the corrected count. A successful repair reduces one risk. Both readers can still misunderstand the same phrase.
4. Open **Evaluation**. Find the two missed reference labels. Why could accuracy match between modes when hybrid blocked more reports? Read the [evaluation](../evaluation.md) and check the frozen labels before answering.
5. Inspect **Human review** privately. A verified report passed configured checks. A human-approved report also has a decision bound to one exact version. Gmail acceptance and the personal inbox observation are separate events. The real delivery is complete. Leave the message hidden during a public walkthrough.

A Streamlit **rerun** means Python redraws the interface after a click. A new analysis requires a separate action. Session state remembers the selected page and current run while the browser connection lasts. SQLite remembers completed work after a refresh. Use **Run history** to open it. No recovery happens automatically.

## 2. Early-career software engineer

Read [app.py](../../app.py) in this order.

- `research` builds the controls. `enqueue` checks a one-use token and records a job. `main` removes it before calling [service.start](../../workstation/service.py). A filter change has no job to execute. `fastReruns` is disabled and a filesystem lock rejects overlapping UI analyses. An intentional second submission after returning to Research is a new request.
- `start` calls existing scope validation, checks local prerequisites and invokes [workflow.execute](../../src/medlynx/workflow.py). No new screening rules live in the interface. The shared [revision_builder](../../scripts/revision_demo.py) deliberately changes one draft per demonstration. Look for the closure variable that makes the next attempt clean.
- `open_run` stores an ID and selects a section. `result` loads the authoritative record. Compare [service.history and restore](../../workstation/service.py) with the CLI show path. Follow the progression from form to submitted job to saved run to read-only inspection. Empty, partial, blocked and failed outcomes must remain distinguishable.
- [screening, evidence and critic](../../workstation/results.py) read domain objects, including recorded observations and review rounds. [ui.table and prose](../../workstation/ui.py) escape dynamic strings. `service.reduced` restricts the JSON download to verified evidence. Confirm that an edited draft fails the equality check.
- Expected problems use `Notice` with fixed instructions. Unexpected exceptions show a generic recovery message. Private details must never enter an error banner. [reports.evaluation](../../workstation/reports.py) reads reviewed JSON without contacting PubMed or LangSmith.

Run these checks from the root using a new temporary path each time.

```powershell
uv run --frozen pytest -q tests/test_workstation.py --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
uv run --frozen pytest -q --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
$env:MEDLYNX_TEST_MODEL = "1"
$env:MEDLYNX_TEST_LIVE = "1"
uv run --frozen pytest -q --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
Remove-Item Env:MEDLYNX_TEST_MODEL, Env:MEDLYNX_TEST_LIVE
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv lock --check
uv pip check
```

The full opt-in suite needs the local MiniLM files and live public PubMed access. Gmail uses test doubles. The [AppTest fixtures](../../tests/test_workstation.py) inject a temporary database and replace retrieval. The graph, decisions and revisions still execute. Find the assertion that checks the entire email body, including its final newline.

## 3. Senior engineer

**Authority and replay.** A browser session can hold a stale snapshot. Read [review](../../workstation/results.py), [Reply.validate_for](../../src/medlynx/approval.py), [workflow.execute](../../src/medlynx/workflow.py) and [Ledger.reserve](../../src/medlynx/ledger.py). Draw a timeline in which two tabs show version one, a CLI user requests changes and another user tries the old hash. Identify which checks are enforced durably. A disabled button cannot secure an approval. The CLI confirmation controls the irreversible step. Explain why a process dying after provider acceptance can leave an unknown outcome even with a reservation.

**Concurrency and durability.** Contrast the one-use UI token, the workstation file lock and the ledger's database constraints. They solve different problems. Timings use a context-local list and disappear on refresh. Evidence is checkpointed. The history index depends on the installed SQLite saver schema and scans the latest checkpoint per run. What must be tested before upgrading that dependency? How would pagination and a dedicated read model change the cost?

**Production design exercise.** For multiple users, define authenticated identities, project access and least privilege for evidence and sign-off. Move long-running work to durable jobs with idempotency keys, controlled cancellation and explicit retention. Replace local model and index contention with bounded workers. Use transactional coordination for irreversible actions and record audit events without raw content. Define observability access, incident response and independent clinical evaluation before any clinical use. None of those facilities are claimed here.

**Practice.** Reproduce a timeout using the controlled PubMed test. Explain why a failure differs from zero matches. Compare the held-out classification matrix with terminal counts. Locate where a v2 readback delay is retried and show why that cannot replay a write. Finish with one limitation you can demonstrate from saved evidence and one change you would test before implementing.
