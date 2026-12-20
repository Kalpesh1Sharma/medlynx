# Candidate annotation worksheet · review pending

Reviewer __________   Date __________   Dataset hashes checked __________

Use this private worksheet to challenge the AI-authored references. It records no completed human judgment. Review each case before looking at its key. The first command shows only the record ID, year and numbered source sentences. The second reveals the references after you have written an independent answer.

```powershell
$ids = 'DEV03','DEV04','DEV06','DEV08','HOLD01','HOLD07','HOLD12','HOLD13','HOLD14','HOLD17','HOLD20'
$cases = foreach ($file in 'evaluation/development.json','evaluation/heldout.json') {
    Get-Content -LiteralPath $file -Raw | ConvertFrom-Json | ForEach-Object { $_ } | Where-Object { $_.id -in $ids }
}
foreach ($case in $cases) {
    $case.id
    $case.year
    $i = 0
    foreach ($sentence in $case.sentences) { $i += 1; "$i. $sentence" }
}
```

For each, record human status, adult eligibility, type 2 diabetes, random allocation, reported enrollment, treatment contrast, cardiovascular endpoint and publication year. Cite sentence numbers or metadata. State a competing interpretation and any definite exclusion. Judge classification independently of whether counts suffice for a report.

| ID | Focus | Facts and sentence numbers | Your verdict and uncertainty | Agreement after reveal / proposed adjudication |
| --- | --- | --- | --- | --- |
| DEV03 | Allocation wording | | | |
| DEV04 | Treatment role | | | |
| DEV06 | Total versus arm sizes | | | |
| DEV08 | Instruction in a passage | | | |
| HOLD01 | Boundaries and arm allocation | | | |
| HOLD07 | Population scope | | | |
| HOLD12 | Enrollment versus other counts | | | |
| HOLD13 | Total evidence | | | |
| HOLD14 | Contradictory numbers | | | |
| HOLD17 | Outcome type | | | |
| HOLD20 | Evidence of randomization | | | |

```powershell
$cases | Select-Object id, verdict, reason, facts, witnesses | ConvertTo-Json -Depth 8
```

Keep signed notes separately. Never edit the frozen files or silently recalculate the published results. If a label is challenged, record the original, alternative, reason and whether a new benchmark version or independent reviewer is needed. This exercise is candidate review, not clinical expert validation.
