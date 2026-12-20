# Private submission checklist

This is preparation only. No recipient, URL, submission or authorization is assumed.

## Candidate sign-off

- [ ] Review [final readiness](phase-8.md), [matrix](acceptance-matrix.md), [README](../README.md), [diagrams](system.md) and [AI disclosure](ai-assistance.md).
- [ ] Complete [annotation review](annotation-review.md). Record disagreements separately. Keep both frozen files unchanged.
- [ ] Inspect `pyproject.toml`, `uv.lock`, `.python-version`, `.env.example`, `.streamlit/config.toml` and both prompt constants in `src/medlynx/semantic.py` and `provider.py`.
- [ ] Check [three answers](answers.md), [metrics](evaluation.md), [reliability](reliability.md), [test and delivery evidence](../artifacts/evaluation/phase8-audit.json) and [confirmed provider spans](../artifacts/evaluation/phase8-traces.json).
- [ ] Capture sanitized views of the existing LangSmith roots while available. Follow [retention and screenshot instructions](observability.md). Exports already provide durable evidence. Do not resend mail or publish more runs.
- [ ] Rehearse, record and review the [eight-minute walkthrough](walkthrough.md). Remove personal data and verify that the reviewer can access the recording.
- [ ] Confirm the assessment owner's redistribution terms. The source ZIP excludes the owner's PDF and JSON. Reviewers need their own unchanged copies in `requirements/`. Keep even reduced evidence private.
- [ ] Inspect the exact ZIP and verify its SHA-256 against the accompanying checksum. It should contain source, tests, configuration examples, documentation and sanitized artifacts. It must exclude `.git`, local models, credentials, private URLs, databases, screenshots and runtime state. Rebuild and recheck after any changes.
- [ ] Prefer the sanitized ZIP. Do not share the local Git history, which includes personal author metadata. If a repository is later authorized, use a fresh private history with a privacy-safe author identity, then grant named reviewers access and verify it. Never publish the assessment materials.
- [ ] Verify the assessment contact against the original correspondence. Replace placeholders, select only approved attachments and obtain final candidate authorization before sending.

## Optional Claude work

**Unperformed.** No callable authenticated Claude or Claude PubMed integration was available in the working session. The candidate's own Claude entitlement is unknown. Medlynx E-utilities results are separate evidence and cannot satisfy this stretch. Do not buy access.

1. On the candidate's own free account, check [custom skill availability](https://support.claude.com/en/articles/12512180-use-skills-in-claude) and the [PubMed connector](https://claude.com/marketplace/plugins/pubmed-connector). If either is unavailable, document the exact access limitation and stop this optional portion.
2. In Claude create `clinical-evidence-review/SKILL.md` with the name and a description in YAML front matter. Specify the human, adult type 2 diabetes, randomized design, 2015+, total above 50, metformin comparison and cardiovascular outcome criteria. Include exclusion precedence, abstention, no pooling and an evidence table with PMID, URL, date, design, population, arms, total, outcome, event fractions, follow-up, supporting quotation, limitations and verdict. Use [Anthropic's packaging instructions](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). Enable it under Customize → Skills.
3. Enable the actual PubMed connector and confirm its call in Claude. Use only public research terms. Do not upload the PDF, fictional corpus, application state or secrets.
4. Proposed first prompt, not executed here. “Use clinical-evidence-review and the PubMed connector to identify recent trials of metformin and cardiovascular outcomes in adults with type 2 diabetes. Define recent as the five years through today. Give a one-page brief with the query, date, screened records, linked PMIDs, decisions and limitations. Use only eligible studies for outcome synthesis.”
5. Save the first result privately. Inspect whether background metformin was confused with a randomized comparison. Proposed refinement, also unexecuted. “For every candidate, quote the randomized arms separately from background medications. Mark missing eligibility facts unresolved and give no efficacy synthesis when nothing qualifies.” Explain the observed difference even if the change did not help.
6. Open two returned PubMed abstracts independently. For each record write down the PMID, URL, claim, exact supporting passage, discrepancy and correction. Compare against the final one-page brief. Preserve the actual skill, both prompts, sanitized connector-call screenshots, verification notes, change rationale and final brief. Claim only steps actually performed.

## Candidate email draft · unsent

**Subject** — Brainbox Engineering Graduate Programme — Medlynx assessment

Hello,

I’m submitting Medlynx, my clinical literature screening assessment. The private source package contains the setup instructions, implementation, evaluation, cited answers, AI assistance disclosure and reduced evidence of the approved Gmail delivery and LangSmith runs.

Source package — [attach the approved ZIP or insert authorized private access details]

Walkthrough — [insert tested private recording link]

The package expects the two original assessment files in the requirements folder. It excludes credentials, private runtime state and the original assessment files. The README explains how to reproduce the local workflow.

Thank you for reviewing my submission.

[Candidate name]
