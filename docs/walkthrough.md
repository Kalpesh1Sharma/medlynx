# Eight-minute technical walkthrough

Target 8 minutes including transitions. This is a proposed sequence. The candidate has not recorded it. Rehearse on an isolated local desktop, keep notifications off and close terminals showing secrets. Confirm the exact windows before starting.

## Preflight

In PowerShell at the root, run the following after [setup](../README.md#run-from-the-repository-root).

```powershell
ollama list
uv run --frozen streamlit run app.py
```

On **Research**, select the synthetic corpus and Hybrid, check model availability, keep private review unchecked and run once before recording. Save the run ID from Timings. Prepare **Critic demo** once. Reopen either via **Run history**. Cold model loading can exceed the planned speaking time. Label saved replays accurately. No Gmail consent, CLI review, reconciliation or trace publication is needed.

For a terminal-only demonstration with no review option, use the following when the UI is idle.

```powershell
$r = uv run --frozen medlynx run --source synthetic --mode hybrid --question "Which synthetic studies qualify under the screening rules?" | ConvertFrom-Json
$r.decisions | Select-Object record_id,verdict,missing,failed
$r.draft.synthesis
$d = uv run --frozen python scripts/revision_demo.py | ConvertFrom-Json
$d.history.review.status
```

## Timed sequence

| Time | Exact screen or file | Explain and demonstrate |
| --- | --- | --- |
| 0:00–0:45 | [System diagram](system.md), `workflow.build_graph` | Explain the fixed question and safety boundary. Four Python agents share state. Briefly disclose Codex assistance and your own candidate actions. A simpler coordinator was an alternative. LangGraph preserves human interruption and revision history. |
| 0:45–1:30 | Research → Hybrid → Analysis report → Timings | Start or reopen the genuine synthetic hybrid run. Point out fixed MiniLM retrieval, all eight records and local Qwen checks. Use the actual displayed timings. Separate generative readings from deterministic rules and prose. |
| 1:30–2:15 | Screening → Needs Review → SYN003 → Original abstract | Show the missing enrollment. Contrast SYN006 at exactly 50 and SYN004 in 2014. Use a sentence witness. Show that a relevance score never appears in `screening.decide`. |
| 2:15–3:00 | Evidence → outcome and limitations → [live answer](answers.md) | Read the six arm fractions. Explain mixed direction, missing intervals and unlike endpoints. Switch explicitly to real PubMed evidence. State the five-year window and why none of the five met all criteria. |
| 3:00–3:55 | Critic demo → Critic → drafts 1 and 2 | Identify the changed count and invented citation. Show the first blocking findings and corrected second review. Point to `critic.grounded_counts` and `workflow.critique`. Explain the two-repair limit. |
| 3:55–4:45 | [Reduced receipt](../artifacts/evaluation/phase8-audit.json), `approval.checked`, `Ledger.reserve` | Show matching hash checks, decision, reservation, attempt, acceptance and later receipt timestamps. Explain how a crash can leave uncertainty. Do not expose an address, raw snapshot, message ID or private URL. |
| 4:45–5:30 | Observability → both roots and [span export](../artifacts/evaluation/phase8-traces.json) | Show real provider confirmation, nested tools, tokens and the first failed Critic span. Explain the AWS 403 fix and temporary 404. No new writes. |
| 5:30–6:20 | Evaluation → Held-out → Rules / Hybrid | Show 20/22 in both modes, precision 5/5, recall 5/6 and macro F1 0.9084. Compare 0.91 versus 25.26 seconds and five hybrid blocks. Distinguish completed reports from accurate labels. |
| 6:20–7:25 | [Before](../artifacts/evaluation/phase6-critic-before.json), [after](../artifacts/evaluation/phase6-critic-after.json), `critic.contrary_passages` | Tell the failure story below. Distinguish development results from the two unchanged held-out errors. |
| 7:25–8:00 | [Limitations and readiness](phase-8.md) | State the trust boundary, restricted English extraction, small AI-authored labels and manual recovery. Explain what you tested yourself and where AI assisted. Close with the next useful experiment. |

## The failure to defend

DEV03 said the participants were never randomized. A positive design cue survived recognition. Eligibility included the record and the Critic repeated the same recognition, so agreement amplified the same mistake. DEV04 and DEV05 showed related treatment and endpoint polarity errors. A second pass through a shared function was insufficient.

The correction handles the explicit constructions in `agents/extraction.py` and uses a separate token-window check in `agents/critic.py`. The [regression](../tests/test_phase6.py) injects the former wrong reading into the Critic to test the additional veto. On the same development cases, correct decisions rose from 7/10 to 10/10 and verified false inclusions fell from three to zero. Isolated faults detected rose from 13/16 to 16/16. Valid controls wrongly rejected fell from 2/3 to 0/3 after two safe wording variants were admitted.

A second model would add cost and might share the failure. Wider rules might reject correct phrasing. The finite window can miss a distant negation and cannot establish clinical truth. Test new source wording with independent annotations and measure false rejections alongside detected defects. Do not describe a development repair as a held-out gain.

## Backup and recording checklist

- If Ollama is down, demonstrate the rules run. Use [recorded hybrid evidence](../artifacts/evaluation/phase7-verification.json) and [actual earlier model results](../artifacts/evaluation/phase4-hybrid.json) with their dates.
- For a slow public service show the [saved five-record sample](../artifacts/evaluation/phase6-pubmed.json) and [cited answers](answers.md). State explicitly that this is a prior retrieval.
- If LangSmith is unavailable or expired, use the saved v2 export and original [confirmed IDs](../artifacts/evaluation/phase6-external.json). A local preview alone would be insufficient.
- If Streamlit fails, use the CLI commands above in rules mode and review the stored artifacts. Avoid running multiple index clients at once.
- Check microphone, screen resolution, cursor visibility, font size and total time. Keep private browser profiles, account avatars, tokens, recipient addresses, clipboard suggestions and dashboard URLs out of view.
- Review the entire recording before sharing. Confirm accurate captions, readable evidence and explicit AI disclosure. Test access as an intended reviewer. Keep recording and links private until final authorization.
